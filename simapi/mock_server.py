"""Servidor REST simulado por proyecto.

Cada proyecto de SimAPI puede escuchar en su propio puerto (por defecto 8080,
8090, ...). El enrutador, la seguridad por Bearer Token / cookie de rol y la
memoria en RAM replican el comportamiento descrito en el diseno original.
"""

from __future__ import annotations

import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import unquote, urlsplit

from .store import HTTP_METHODS, Store, sample_object

STATUS_LABELS = {
    200: "OK",
    201: "Created",
    204: "No Content",
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    500: "Internal Server Error",
    503: "Service Unavailable",
}

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-SimAPI-Cookie",
    "Access-Control-Max-Age": "600",
}

MASKED_FIELDS = {"correo", "email", "e-mail"}


def _match_route(endpoints: list[dict], pathname: str) -> tuple[dict | None, dict]:
    clean_request = pathname.rstrip("/") or "/"

    for endpoint in endpoints:
        clean_endpoint = endpoint["path"].rstrip("/") or "/"
        if clean_endpoint == clean_request:
            return endpoint, {}

    request_parts = clean_request.split("/")
    for endpoint in endpoints:
        endpoint_parts = (endpoint["path"].rstrip("/") or "/").split("/")
        if len(endpoint_parts) != len(request_parts):
            continue
        params: dict[str, str] = {}
        matched = True
        for index, segment in enumerate(endpoint_parts):
            if segment.startswith(":"):
                params[segment[1:]] = request_parts[index]
            elif segment != request_parts[index]:
                matched = False
                break
        if matched:
            return endpoint, params
    return None, {}


def _mask_record(record: dict) -> dict:
    masked = dict(record)
    for key in list(masked.keys()):
        if str(key).lower() in MASKED_FIELDS:
            masked[key] = "***@oculto.com"
    return masked


class _MockHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class MockServer:
    """Envoltura de un ThreadingHTTPServer asociado a un proyecto."""

    def __init__(self, project_id: str, host: str, port: int, store: Store) -> None:
        self.project_id = project_id
        self.host = host
        self.port = port
        self.store = store
        handler = _make_handler(project_id, store)
        self.httpd = _MockHTTPServer((host, port), handler)
        self.thread = threading.Thread(
            target=self.httpd.serve_forever,
            name=f"simapi-mock-{project_id}-{port}",
            daemon=True,
        )

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        try:
            self.httpd.shutdown()
        finally:
            self.httpd.server_close()
        if self.thread.is_alive():
            self.thread.join(timeout=2)


class ServerManager:
    """Arranca, detiene y reconcilia los servidores simulados."""

    def __init__(self, store: Store, host: str = "127.0.0.1", reserved_ports: set[int] | None = None) -> None:
        self.store = store
        self.host = host
        self.reserved_ports = set(reserved_ports or set())
        self._servers: dict[str, MockServer] = {}
        self._runtime: dict[str, dict] = {}
        self._lock = threading.RLock()

    # -- estado publico ----------------------------------------------------
    def status(self) -> dict:
        with self._lock:
            return {key: dict(value) for key, value in self._runtime.items()}

    def is_running(self, project_id: str) -> bool:
        with self._lock:
            return project_id in self._servers

    # -- reconciliacion ----------------------------------------------------
    def reconcile(self) -> dict:
        """Sincroniza los procesos de escucha con el estado persistido."""
        state = self.store.snapshot()
        with self._lock:
            desired_ids = {project["id"] for project in state["projects"]}
            for project_id in list(self._servers):
                if project_id not in desired_ids:
                    self._stop_locked(project_id)

            for project in state["projects"]:
                project_id = project["id"]
                running = self._servers.get(project_id)
                wanted = bool(project.get("serverActive"))
                if wanted and running is None:
                    self._start_locked(project)
                elif not wanted and running is not None:
                    self._stop_locked(project_id, error=None)
                elif wanted and running is not None and running.port != project["port"]:
                    self._stop_locked(project_id, clear_error=True)
                    self._start_locked(project)

            for project in state["projects"]:
                self._runtime.setdefault(
                    project["id"],
                    {"running": False, "host": self.host, "port": project["port"], "error": None},
                )
                self._runtime[project["id"]]["port"] = project["port"]
            return self.status()

    def _start_locked(self, project: dict) -> None:
        project_id = project["id"]
        port = int(project.get("port") or 8080)
        runtime = self._runtime.setdefault(
            project_id, {"running": False, "host": self.host, "port": port, "error": None}
        )
        if port in self.reserved_ports:
            runtime.update({"running": False, "port": port, "error": f"El puerto {port} esta reservado por la interfaz."})
            return
        try:
            server = MockServer(project_id, self.host, port, self.store)
            server.start()
        except OSError as exc:
            runtime.update(
                {
                    "running": False,
                    "port": port,
                    "error": f"No se pudo abrir el puerto {port}: {exc.strerror or exc}",
                }
            )
            return
        self._servers[project_id] = server
        runtime.update({"running": True, "port": port, "host": self.host, "error": None})

    def _stop_locked(self, project_id: str, error: str | None = None, clear_error: bool = False) -> None:
        server = self._servers.pop(project_id, None)
        if server is not None:
            try:
                server.stop()
            except OSError:
                pass
        runtime = self._runtime.setdefault(project_id, {"running": False, "host": self.host, "port": 8080, "error": None})
        runtime["running"] = False
        if clear_error:
            runtime["error"] = None
        elif error is not None:
            runtime["error"] = error

    def shutdown(self) -> None:
        with self._lock:
            for project_id in list(self._servers):
                self._stop_locked(project_id)
            self._runtime.clear()


# ---------------------------------------------------------------------------
# Handler HTTP
# ---------------------------------------------------------------------------
def _make_handler(project_id: str, store: Store):
    class SimAPIHandler(BaseHTTPRequestHandler):
        server_version = "SimAPI/1.0"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        # -- utilidades ----------------------------------------------------
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
            # Silencio: el registro visible esta en la UI de SimAPI.
            return

        def _read_json(self) -> tuple[Any, str | None]:
            raw = getattr(self, "_body_bytes", b"")
            if not raw:
                return {}, None
            try:
                return json.loads(raw.decode("utf-8")), None
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                return None, f"JSON invalido en el cuerpo de la peticion: {exc}"

        def _send(self, status: int, payload: Any = None, extra_headers: dict | None = None) -> None:
            body = b""
            if status != 204 and payload is not None:
                if isinstance(payload, str):
                    body = payload.encode("utf-8")
                else:
                    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")

            self.send_response(status)
            for key, value in CORS_HEADERS.items():
                self.send_header(key, value)
            if body:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            else:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-SimAPI-Project", project_id)
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _send_error_json(self, status: int, message: str, **extra: Any) -> None:
            payload = {"status": status, "error": STATUS_LABELS.get(status, "Error"), "detalle": message}
            payload.update(extra)
            self._send(status, payload)

        # -- metodos HTTP --------------------------------------------------
        def do_OPTIONS(self) -> None:  # noqa: N802
            self._send(204)

        def do_GET(self) -> None:  # noqa: N802
            self._handle("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._handle("POST")

        def do_PUT(self) -> None:  # noqa: N802
            self._handle("PUT")

        def do_DELETE(self) -> None:  # noqa: N802
            self._handle("DELETE")

        def do_HEAD(self) -> None:  # noqa: N802
            self._send_error_json(405, "El metodo HEAD no esta habilitado en el simulador.", allow=list(HTTP_METHODS))

        # -- nucleo --------------------------------------------------------
        def _handle(self, method: str) -> None:
            # Consume siempre el cuerpo para no corromper la conexion keep-alive
            # cuando la peticion se rechaza antes de leer el JSON.
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except (TypeError, ValueError):
                length = 0
            if length > 1_000_000:
                self._body_bytes = b""
                self._send(400, {"status": 400, "error": "Bad Request", "detalle": "El cuerpo de la peticion es demasiado grande."})
                return
            self._body_bytes = self.rfile.read(length) if length > 0 else b""

            project = store.get_project(project_id)
            if project is None:
                self._send_error_json(404, "El proyecto no existe o fue eliminado.")
                return

            parsed = urlsplit(self.path)
            pathname = unquote(parsed.path or "/")
            endpoint, params = _match_route(project["endpoints"], pathname)
            if endpoint is None:
                self._send(404, {
                    "status": 404,
                    "error": "Ruta no encontrada",
                    "ruta_solicitada": pathname,
                })
                return

            method_cfg = (endpoint.get("methods") or {}).get(method)
            if not method_cfg or not method_cfg.get("enabled"):
                self._send(405, {
                    "status": 405,
                    "error": f"El metodo {method} no esta habilitado para {endpoint['path']}",
                    "metodos_habilitados": [
                        verb for verb in HTTP_METHODS
                        if (endpoint.get("methods") or {}).get(verb, {}).get("enabled")
                    ],
                })
                return

            security = project.get("security") or {}
            if endpoint.get("requireToken") or security.get("globalTokenEnforce"):
                expected = f"Bearer {security.get('bearerToken', '')}"
                provided = (self.headers.get("Authorization") or "").strip()
                if not hmac.compare_digest(provided, expected):
                    self._send(401, {
                        "status": 401,
                        "error": "Unauthorized",
                        "detalle": "Se requiere encabezado Authorization con Bearer Token valido.",
                    })
                    return

            role = self._cookie_role(project)
            guest = role == "invitado"
            guest_behavior = security.get("guestBehavior", "forbidden")
            if endpoint.get("checkCookieRole") and guest and guest_behavior == "forbidden":
                self._send(403, {
                    "status": 403,
                    "error": "Forbidden",
                    "cookie": security.get("cookieName", "simapi_role"),
                    "detalle": 'El rol "invitado" no tiene permisos para este recurso.',
                })
                return

            status = int(method_cfg.get("status") or 200)
            source = method_cfg.get("source") or "hardcoded"
            entity_id = endpoint.get("entityId") or ""

            if source == "hardcoded" or not entity_id:
                body = method_cfg.get("body", "{}")
                try:
                    payload = json.loads(body)
                except (TypeError, json.JSONDecodeError):
                    payload = body
                self._send(status, payload)
                return

            entity = next((e for e in project.get("entities", []) if e["id"] == entity_id), None)
            if entity is None:
                self._send(404, {
                    "status": 404,
                    "error": "Entidad no encontrada",
                    "detalle": f"La entidad vinculada {entity_id} ya no existe.",
                })
                return

            target_id = params.get("id")
            target_number: int | None = None
            if target_id is not None:
                try:
                    target_number = int(target_id)
                except (TypeError, ValueError):
                    target_number = None

            if method == "GET":
                records = project.get("memory", {}).get(entity_id, [])
                if target_id is not None:
                    record = next(
                        (r for r in records if str(r.get("id")) == str(target_id)), None
                    )
                    if record is None:
                        self._send(404, {
                            "status": 404,
                            "error": f"No existe registro con id={target_id} en {entity.get('name', entity_id)}",
                        })
                        return
                    payload = dict(record)
                else:
                    payload = [dict(r) for r in records]

                if endpoint.get("checkCookieRole") and guest and guest_behavior == "masked":
                    payload = (
                        [_mask_record(r) for r in payload]
                        if isinstance(payload, list)
                        else _mask_record(payload)
                    )
                self._send(status, payload)
                return

            if method == "POST":
                incoming, error = self._read_json()
                if error:
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": error})
                    return
                if not isinstance(incoming, dict):
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": "El cuerpo debe ser un objeto JSON."})
                    return

                def create(project_data: dict) -> Any:
                    records = project_data.setdefault("memory", {}).setdefault(entity_id, [])
                    next_id = 1
                    numeric = [int(r.get("id")) for r in records if str(r.get("id", "")).isdigit()]
                    if numeric:
                        next_id = max(numeric) + 1
                    base = sample_object(entity)
                    record = {**base, **incoming, "id": next_id}
                    records.append(record)
                    return record

                try:
                    created = store.mutate_project(project_id, create)
                except KeyError:
                    self._send(404, {"status": 404, "error": "Proyecto no encontrado"})
                    return
                self._send(status, created, {"Location": f"{endpoint['path'].rstrip('/')}/{created.get('id')}"})
                return

            if method == "PUT":
                incoming, error = self._read_json()
                if error:
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": error})
                    return
                if not isinstance(incoming, dict):
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": "El cuerpo debe ser un objeto JSON."})
                    return

                def update(project_data: dict) -> Any:
                    records = project_data.setdefault("memory", {}).setdefault(entity_id, [])
                    index = 0
                    if target_id is not None:
                        index = next(
                            (i for i, r in enumerate(records) if str(r.get("id")) == str(target_id)), -1
                        )
                    if not records or index == -1 or index >= len(records):
                        return None
                    records[index] = {**records[index], **incoming}
                    return records[index]

                updated = store.mutate_project(project_id, update)
                if updated is None:
                    self._send(404, {"status": 404, "error": "Not Found", "detalle": "Registro no encontrado"})
                    return
                self._send(status, updated)
                return

            if method == "DELETE":
                def delete(project_data: dict) -> Any:
                    records = project_data.setdefault("memory", {}).setdefault(entity_id, [])
                    index = 0
                    if target_id is not None:
                        index = next(
                            (i for i, r in enumerate(records) if str(r.get("id")) == str(target_id)), -1
                        )
                    if not records or index == -1 or index >= len(records):
                        return None
                    return records.pop(index)

                removed = store.mutate_project(project_id, delete)
                if removed is None:
                    self._send(404, {"status": 404, "error": "Not Found", "detalle": "Registro no encontrado"})
                    return
                if status == 204:
                    self._send(204)
                else:
                    self._send(status, {"eliminado": True, "registro": removed})
                return

            self._send_error_json(405, "Metodo no soportado por el simulador.")

        def _cookie_role(self, project: dict) -> str:
            """Lee la cookie simulada o la cabecera X-SimAPI-Cookie.

            Los clientes HTTP no siempre pueden fijar cookies arbitrarias, por
            eso el simulador envia X-SimAPI-Cookie con el formato
            ``nombre=valor``. Tambien se acepta la cabecera Cookie real.
            """
            cookie_name = (project.get("security") or {}).get("cookieName", "simapi_role")
            raw_values = [
                self.headers.get("X-SimAPI-Cookie"),
                self.headers.get("Cookie"),
            ]
            for raw in raw_values:
                if not raw:
                    continue
                for part in raw.split(";"):
                    part = part.strip()
                    if not part:
                        continue
                    if "=" in part:
                        key, value = part.split("=", 1)
                        if key.strip() == cookie_name:
                            return value.strip().strip('"')
                    elif part == raw.strip():
                        # Permite enviar solo el rol: "admin" / "invitado".
                        return part
            return ""

    return SimAPIHandler
