#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Pablo Gomez
# SPDX-License-Identifier: MIT
#
# Licensed under the MIT License. See the LICENSE file in the project root
# for the full license text.

"""
web_server.py

Servidor HTTP sencillo para endpoints registrados manualmente.

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from __future__ import annotations

import threading
from http.server import ThreadingHTTPServer
from typing import List

from sim_api.http_handler import make_registry_handler
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry
from sim_api.Subsystems.WebServer.endpoint_entity import EndpointEntity


class WebServer:
    """Servidor HTTP ligero basado en ``EndpointRegistry``.

    Ejemplo::

        registry = EndpointRegistry()
        registry.add_endpoint("hello", EndpointType.GET, ResponseJson('{"ok": true}'))
        server = WebServer(7777, registry=registry)
        server.start_server(background=True)
    """

    def __init__(self, port: int = 7777, host: str = "127.0.0.1", registry: EndpointRegistry | None = None) -> None:
        self.host = host
        self.port = port
        self.registry = registry or EndpointRegistry()
        self.endpoints: List[EndpointEntity] = self.registry.get_endpoints()
        handler = make_registry_handler(self.registry)
        self.server = ThreadingHTTPServer((host, port), handler)
        self.server.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start_server(self, background: bool = False) -> None:
        """Arranca el servidor; por defecto bloquea hasta que se detenga."""
        if background:
            self.start_background()
            return
        self.server.serve_forever()

    def start_background(self) -> threading.Thread:
        if self._thread is not None and self._thread.is_alive():
            return self._thread
        self._thread = threading.Thread(
            target=self.server.serve_forever,
            name=f"simapi-web-{self.port}",
            daemon=True,
        )
        self._thread.start()
        return self._thread

    def stop_server(self) -> None:
        try:
            self.server.shutdown()
        finally:
            self.server.server_close()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2)

    def __enter__(self) -> "WebServer":
        self.start_background()
        return self

    def __exit__(self, *exc_info) -> None:
        self.stop_server()
