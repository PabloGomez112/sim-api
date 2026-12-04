#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Pablo Gomez
# SPDX-License-Identifier: MIT
#
# Licensed under the MIT License. See the LICENSE file in the project root
# for the full license text.

from sim_api.Utils.endpoint_types import EndpointType


"""
endpoint_identity.py

Archivo encargado de definir la clase de Endpoints junto con todos sus metodos

Autor: Pablo Gomez
Creado: 2026-11-30
"""





class EndpointEntity():
    def __init__(self, name: str, request_type: EndpointType) -> None:
        self.name = ""
        self.request_type = request_type

    def set_name(self, name):
        self.name = "/" + name

    def get_name(self) -> str:
        return self.name
    
    def set_type(self, type: EndpointType) -> None:
        self.request_type = type
    
    def get_type(self) -> EndpointType:
        return self.request_type


