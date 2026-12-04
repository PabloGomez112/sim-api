#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Pablo Gomez
# SPDX-License-Identifier: MIT
#
# Licensed under the MIT License. See the LICENSE file in the project root
# for the full license text.

"""
web_handler.py

Script encargado de recibir todas las peticiones que lleguen a traves de la red

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from http.server import BaseHTTPRequestHandler
from .endpoint_entity import EndpointEntity
from sim_api.Utils.endpoint_types import EndpointType
from sim_api.Utils.LogManager import log_message
from typing import List

class RequestHandler(BaseHTTPRequestHandler):
    def __init__(self, request, client_address, server) -> None:
        super().__init__(request, client_address, server)
        
        self.endpoints: List[EndpointEntity] = list()


    def add_endpoint(self, name: str,  req_type: EndpointType):
        """
        Agrega un endpoint a la lista de endpoints activos
        a name se le agrega el prefijo '/' para que concuerde como un endpoint
        """

        new_endpoint = EndpointEntity(name, req_type)
        self.endpoints.append(new_endpoint)

    def remove_endpoint(self, name: str):
        for i in range(len(self.endpoints)):
            if name == self.endpoints[i].get_name():
                self.endpoints.pop(i)
                break


    def do_GET(self):
        log_message(__file__, f"REQUEST_GET on  {self.path}")

        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write("<html><title>SIM-API</title><body><h1>Hello World!</h1></body></html>".encode("utf-8"))


