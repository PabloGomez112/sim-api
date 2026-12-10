"""Pruebas del backend de SimAPI (sin entorno gráfico)."""

from __future__ import annotations

import json
import socket
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from sim_api import EndpointRegistry, EndpointType, ResponseJson, WebServer
from sim_api.server import ServerManager
from simapi.store import Store


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def project_state(port: int) -> dict:
    return {
        "activeProjectId": "p1",
        "selectedEndpointId": "e1",
        "projects": [{
            "id": "p1",
            "name": "Demo",
            "port": port,
            "serverActive": True,
            "groups": ["General"],
            "security": {
                "bearerToken": "token-test",
                "globalTokenEnforce": False,
                "cookieName": "role",
                "guestBehavior": "forbidden",
            },
            "entities": [
                {"id": "ent", "name": "Item", "fields": [
                    {"name": "id", "type": "Int"},
                    {"name": "nombre", "type": "String"},
                    {"name": "correo", "type": "String"},
                ]},
            ],
            "memory": {"ent": [{"id": 1, "nombre": "Uno", "correo": "uno@test.com"}]},
            "endpoints": [
                {
                    "id": "e1",
                    "group": "General",
                    "path": "/items",
                    "entityId": "ent",
                    "requireToken": False,
                    "checkCookieRole": False,
                    "methods": {
                        "GET": {"enabled": True, "status": 200, "source": "memory", "body": "[]"},
                        "POST": {"enabled": True, "status": 201, "source": "memory", "body": "{}"},
                    },
                },
                {
                    "id": "e2",
                    "group": "General",
                    "path": "/items/:id",
                    "entityId": "ent",
                    "requireToken": True,
                    "checkCookieRole": True,
                    "methods": {
                        "GET": {"enabled": True, "status": 200, "source": "memory", "body": "{}"},
                        "PUT": {"enabled": True, "status": 200, "source": "memory", "body": "{}"},
                        "DELETE": {"enabled": True, "status": 204, "source": "memory", "body": "{}"},
                    },
                },
                {
                    "id": "e3",
                    "group": "General",
                    "path": "/saludo",
                    "entityId": "",
                    "requireToken": False,
                    "checkCookieRole": False,
                    "methods": {
                        "GET": {
                            "enabled": True,
                            "status": 200,
                            "source": "hardcoded",
                            "body": json.dumps({"ok": True}),
                        },
                    },
                },
            ],
        }],
    }


class BackendTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.port = free_port()
        self.store = Store(Path(self.tmp.name))
        self.store.replace(project_state(self.port))
        self.manager = ServerManager(self.store, host="127.0.0.1")
        self.manager.reconcile()
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self) -> None:
        self.manager.shutdown()
        self.tmp.cleanup()

    def request(self, method: str, path: str, payload=None, headers=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            self.base + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        try:
            with urllib.request.urlopen(request) as response:
                body = response.read().decode("utf-8")
                return response.status, json.loads(body) if body else None
        except urllib.error.HTTPError as error:
            with error:
                body = error.read().decode("utf-8")
            return error.code, json.loads(body) if body else None

    def test_crud_y_parametros(self) -> None:
        status, body = self.request("GET", "/items")
        self.assertEqual(status, 200)
        self.assertEqual(body[0]["nombre"], "Uno")

        status, body = self.request("POST", "/items", {"nombre": "Dos"})
        self.assertEqual(status, 201)
        self.assertEqual(body["id"], 2)

        auth = {"Authorization": "Bearer token-test"}
        status, body = self.request("GET", "/items/2", headers=auth)
        self.assertEqual(status, 200)
        self.assertEqual(body["nombre"], "Dos")

        status, body = self.request("PUT", "/items/2", {"nombre": "DosX"}, headers=auth)
        self.assertEqual(status, 200)
        self.assertEqual(body["nombre"], "DosX")

        status, body = self.request("DELETE", "/items/2", headers=auth)
        self.assertEqual(status, 204)
        self.assertIsNone(body)

    def test_seguridad_y_errores(self) -> None:
        status, body = self.request("GET", "/items/1")
        self.assertEqual(status, 401)

        auth = {"Authorization": "Bearer token-test"}
        status, body = self.request(
            "GET", "/items/1", headers={**auth, "X-SimAPI-Cookie": "role=invitado"}
        )
        self.assertEqual(status, 403)

        status, body = self.request("GET", "/no-existe")
        self.assertEqual(status, 404)

        status, body = self.request("GET", "/saludo")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})

    def test_cors_options(self) -> None:
        request = urllib.request.Request(self.base + "/items", method="OPTIONS")
        with urllib.request.urlopen(request) as response:
            self.assertEqual(response.status, 204)
            self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), "*")


class RegistryServerTest(unittest.TestCase):
    def test_web_server_manual(self) -> None:
        port = free_port()
        registry = EndpointRegistry()
        registry.clear()
        registry.add_endpoint("hello", EndpointType.GET, ResponseJson('{"message": "Hello"}'))
        server = WebServer(port, registry=registry)
        server.start_background()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/hello") as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.loads(response.read()), {"message": "Hello"})
        finally:
            server.stop_server()


if __name__ == "__main__":
    unittest.main()
