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

Script encargado de crear el servidor HTTP.

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from web_handler import RequestHandler

class WebServer():
    def __init__(self, port: int) -> None:
        
        server_config = ('', port)
        self.server = HTTPServer(server_config, RequestHandler)

    def start_server(self):
        self.server.serve_forever()


server = WebServer(7777)
server.start_server()
