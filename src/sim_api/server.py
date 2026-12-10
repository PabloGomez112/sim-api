"""Servidores REST simulados y su administrador.

``MockServer`` (alias ``ProjectServer``) envuelve un ``ThreadingHTTPServer``
asociado a un proyecto de SimAPI. ``ServerManager`` arranca, detiene y
reconcilia un servidor por proyecto leyendo siempre el estado mas reciente.
"""

from __future__ import annotations

import threading
from http.server import ThreadingHTTPServer
from typing import Any, Protocol

from sim_api.http_handler import make_project_handler


class ProjectStore(Protocol):
    """Contrato minimo que debe cumplir el estado que consume el backend."""

    def snapshot(self) -> dict: ...

    def get_project(self, project_id: str) -> dict | None: ...

    def mutate_project(self, project_id: str, callback) -> Any: ...


class _ThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class MockServer:
    """Envoltura de un servidor HTTP asociado a un proyecto."""

    def __init__(self, project_id: str, host: str, port: int, store: ProjectStore) -> None:
        self.project_id = project_id
        self.host = host
        self.port = port
        self.store = store
        handler = make_project_handler(
            project_id,
            provider=lambda: store.get_project(project_id),
            mutator=lambda callback: store.mutate_project(project_id, callback),
        )
        self.httpd = _ThreadingHTTPServer((host, port), handler)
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


# Nombre descriptivo alternativo.
ProjectServer = MockServer


class ServerManager:
    """Arranca, detiene y reconcilia los servidores simulados de cada proyecto."""

    def __init__(
        self,
        store: ProjectStore,
        host: str = "127.0.0.1",
        reserved_ports: set[int] | None = None,
    ) -> None:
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
            runtime.update({
                "running": False,
                "port": port,
                "error": f"No se pudo abrir el puerto {port}: {exc.strerror or exc}",
            })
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
        runtime = self._runtime.setdefault(
            project_id, {"running": False, "host": self.host, "port": 8080, "error": None}
        )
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

    def __enter__(self) -> "ServerManager":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.shutdown()
