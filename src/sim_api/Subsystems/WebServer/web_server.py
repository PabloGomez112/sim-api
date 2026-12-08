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
from .web_handler import RequestHandler
from .endpoint_entity import EndpointEntity
from sim_api.Utils.endpoint_types import EndpointType
from .response_entity import Response
from typing import List


class WebServer():
    def __init__(self, port: int) -> None:
        server_config = ('', port)
        self.server = HTTPServer(server_config, RequestHandler)
        self.endpoints: List[EndpointEntity] = list()

    def start_server(self):
        self.server.serve_forever()


