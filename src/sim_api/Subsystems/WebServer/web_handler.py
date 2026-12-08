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

from sim_api.Subsystems.WebServer.response_entity import Response, ResponseHtml
from .endpoint_entity import EndpointEntity
from sim_api.Utils.endpoint_types import EndpointType
from sim_api.Utils.LogManager import log_message
from typing import List
from sim_api.Config import DEBUG_MODE
from sim_api.Utils.endpoint_types import EndpointType
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry

class RequestHandler(BaseHTTPRequestHandler):
    def __init__(self, request, client_address, server) -> None: 
        self.endpoint_manager = EndpointRegistry()
        super().__init__(request, client_address, server)
        
    def do_GET(self):
        requested_path_parsed = self.path.split('/')

        if DEBUG_MODE:
            log_message(__file__, f"REQUEST_GET on  {self.path}")
            log_message(__file__, f"PATH Parsed: {requested_path_parsed}")
        
        # Here I need to generate another way to detect endpoints with sub-endpoints -> /example/here
        entity = self.get_endpoint_if_exists(requested_path_parsed[0])

        if entity and entity.request_type == EndpointType.GET:
            self.send_response(200)
            self.send_header(entity.get_response().get_type_key(), entity.get_response().get_type_value())
            self.end_headers()
            self.wfile.write(entity.get_response().get_body().encode("utf-8"))

        else:
            self.send_response(404)
            response = ResponseHtml("<h1>Ocurrio un error...</h1>")
            self.send_header(response.get_type_key(), response.get_type_value())
            self.end_headers()
            self.wfile.write("<html><h1>Ocurrio un error...</h1></html>".encode('utf-8'))
            



    def get_endpoint_if_exists(self, n: str) -> EndpointEntity | None:
        if DEBUG_MODE:
            log_message(__file__, f"Endpoint {n} exists?")
            log_message(__file__, f'Endpoints registered: {self.endpoint_manager.get_endpoints()}')

        for e in self.endpoint_manager.get_endpoints():
            if DEBUG_MODE:
                log_message(__file__, f"Checking if endpoint: {e.get_name()} is equal to: {n}")
            if n == e.get_name():
                return e

        return None

