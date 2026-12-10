"""Handlers HTTP del backend de SimAPI.

El paquete expone dos formas de servir peticiones con la biblioteca estandar:

* ``make_project_handler``: enrutador completo usado por la interfaz de
  escritorio. Cada proyecto aporta sus endpoints, entidades, memoria y
  politicas de seguridad.
* ``make_registry_handler``: enrutador sencillo para registrar endpoints
  manualmente con ``EndpointRegistry`` (util para scripts y pruebas).
"""

from __future__ import annotations

import hmac
import json
from http.server import BaseHTTPRequestHandler
from typing import Any, Callable
from urllib.parse import unquote, urlsplit

from sim_api.Config import DEBUG_MODE
from sim_api.Utils.LogManager import log_message
from sim_api.schema import HTTP_METHODS, sample_object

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
    "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-SimAPI-Cookie",
    "Access-Control-Max-Age": "600",
}

MASKED_FIELDS = {"correo", "email", "e-mail"}

Project = dict[str, Any]
Provider = Callable[[], Project | None]
Mutator = Callable[[Callable[[Project], Any]], Any]


def match_route(endpoints: list[dict], pathname: str) -> tuple[dict | None, dict[str, str]]:
    """Busca la ruta que corresponde a ``pathname`` y devuelve sus parametros."""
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


def mask_record(record: dict) -> dict:
    """Oculta campos sensibles cuando el rol invitado usa el modo enmascarado."""
    masked = dict(record)
    for key in list(masked.keys()):
        if str(key).lower() in MASKED_FIELDS:
            masked[key] = "***@oculto.com"
    return masked


class _SimAPIHandler(BaseHTTPRequestHandler):
    server_version = "SimAPI/2.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    project_id = ""

    # -- utilidades --------------------------------------------------------
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        if DEBUG_MODE:
            log_message(__file__, format % args)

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

        headers = dict(extra_headers or {})
        content_type = "application/json; charset=utf-8"
        for key in ("Content-Type", "Content-Type:"):
            if key in headers:
                content_type = headers.pop(key)
                break
        normalized_headers = {
            key[:-1] if key.endswith(":") else key: value
            for key, value in headers.items()
        }

        self.send_response(status)
        for key, value in CORS_HEADERS.items():
            self.send_header(key, value)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if self.project_id:
            self.send_header("X-SimAPI-Project", self.project_id)
        for key, value in normalized_headers.items():
            self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_error_json(self, status: int, message: str, **extra: Any) -> None:
        payload = {"status": status, "error": STATUS_LABELS.get(status, "Error"), "detalle": message}
        payload.update(extra)
        self._send(status, payload)

    def _consume_body(self) -> bool:
        """Lee el cuerpo para no romper conexiones keep-alive."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        if length > 1_000_000:
            self._body_bytes = b""
            self._send(400, {
                "status": 400,
                "error": "Bad Request",
                "detalle": "El cuerpo de la peticion es demasiado grande.",
            })
            return False
        self._body_bytes = self.rfile.read(length) if length > 0 else b""
        return True

    # -- metodos HTTP ------------------------------------------------------
    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(204)

    def do_HEAD(self) -> None:  # noqa: N802
        self._send_error_json(405, "El metodo HEAD no esta habilitado en el simulador.", allow=list(HTTP_METHODS))

    def do_GET(self) -> None:  # noqa: N802
        self._handle("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._handle("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._handle("PUT")

    def do_PATCH(self) -> None:  # noqa: N802
        self._handle("PATCH")

    def do_DELETE(self) -> None:  # noqa: N802
        self._handle("DELETE")


def make_project_handler(project_id: str, provider: Provider, mutator: Mutator):
    """Crea un handler HTTP enlazado a un proyecto de SimAPI."""

    class ProjectHandler(_SimAPIHandler):
        def _handle(self, method: str) -> None:
            if not self._consume_body():
                return

            project = provider()
            if project is None:
                self._send_error_json(404, "El proyecto no existe o fue eliminado.")
                return

            parsed = urlsplit(self.path)
            pathname = unquote(parsed.path or "/")
            endpoint, params = match_route(project["endpoints"], pathname)
            if endpoint is None:
                self._send(404, {
                    "status": 404,
                    "error": "Ruta no encontrada",
                    "ruta_solicitada": pathname,
                })
                return

            method_cfg = (endpoint.get("methods") or {}).get(method)
            if method == "PATCH":
                # PATCH comparte configuracion con PUT salvo que se defina aparte.
                method_cfg = (endpoint.get("methods") or {}).get("PATCH") or endpoint.get("methods", {}).get("PUT")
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

            if method == "GET":
                records = project.get("memory", {}).get(entity_id, [])
                if target_id is not None:
                    record = next((r for r in records if str(r.get("id")) == str(target_id)), None)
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
                        [mask_record(r) for r in payload]
                        if isinstance(payload, list)
                        else mask_record(payload)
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
                    record = {**sample_object(entity), **incoming, "id": next_id}
                    records.append(record)
                    return record

                try:
                    created = mutator(create)
                except KeyError:
                    self._send(404, {"status": 404, "error": "Proyecto no encontrado"})
                    return
                self._send(status, created, {"Location": f"{endpoint['path'].rstrip('/')}/{created.get('id')}"})
                return

            if method in ("PUT", "PATCH"):
                incoming, error = self._read_json()
                if error:
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": error})
                    return
                if not isinstance(incoming, dict):
                    self._send(400, {"status": 400, "error": "Bad Request", "detalle": "El cuerpo debe ser un objeto JSON."})
                    return

                def update(project_data: dict) -> Any:
                    records = project_data.setdefault("memory", {}).setdefault(entity_id, [])
                    if not records:
                        return None
                    if target_id is not None:
                        index = next(
                            (i for i, r in enumerate(records) if str(r.get("id")) == str(target_id)), -1
                        )
                    else:
                        index = 0
                    if index == -1 or index >= len(records):
                        return None
                    records[index] = {**records[index], **incoming}
                    return records[index]

                updated = mutator(update)
                if updated is None:
                    self._send(404, {"status": 404, "error": "Not Found", "detalle": "Registro no encontrado"})
                    return
                self._send(status, updated)
                return

            if method == "DELETE":
                def delete(project_data: dict) -> Any:
                    records = project_data.setdefault("memory", {}).setdefault(entity_id, [])
                    if not records:
                        return None
                    if target_id is not None:
                        index = next(
                            (i for i, r in enumerate(records) if str(r.get("id")) == str(target_id)), -1
                        )
                    else:
                        index = 0
                    if index == -1 or index >= len(records):
                        return None
                    return records.pop(index)

                removed = mutator(delete)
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
            """Lee la cookie simulada o la cabecera X-SimAPI-Cookie."""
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

    ProjectHandler.project_id = project_id
    return ProjectHandler


def make_registry_handler(registry):
    """Crea un handler que sirve los endpoints de un ``EndpointRegistry``."""

    class RegistryHandler(_SimAPIHandler):
        def _handle(self, method: str) -> None:
            if not self._consume_body():
                return

            parsed = urlsplit(self.path)
            pathname = unquote(parsed.path or "/")
            endpoint = registry.find(pathname)
            if endpoint is None:
                self._send_error_json(404, f"No existe un endpoint registrado en {pathname}.")
                return

            expected = endpoint.get_type().name.upper()
            alias = {"UPDATE": "PUT"}
            if method != expected and alias.get(expected) != method:
                self._send_error_json(
                    405,
                    f"El endpoint {endpoint.get_name()} no acepta {method}.",
                    metodo_esperado=alias.get(expected, expected),
                )
                return

            response = endpoint.get_response()
            body = response.get_body()
            if not isinstance(body, (str, bytes)):
                body = json.dumps(body, ensure_ascii=False, indent=2)
            if isinstance(body, bytes):
                body = body.decode("utf-8")
            self._send(getattr(response, "status", 200), body, {
                response.get_type_key(): response.get_type_value(),
            })

    return RegistryHandler
