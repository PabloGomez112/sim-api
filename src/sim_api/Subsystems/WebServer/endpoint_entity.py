#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Pablo Gomez
# SPDX-License-Identifier: MIT
#
# Licensed under the MIT License. See the LICENSE file in the project root
# for the full license text.

"""
endpoint_entity.py

Archivo encargado de definir la clase de Endpoints junto con todos sus metodos.

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from __future__ import annotations

from typing import List

from sim_api.Subsystems.WebServer.response_entity import Response
from sim_api.Utils.endpoint_types import EndpointType


class EndpointEntity:
    def __init__(self, name: str, request_type: EndpointType, response: Response):
        self._set_name(name)
        self._set_type(request_type)
        self.childs: List[EndpointEntity] = list()
        self._set_response(response)

    def _set_response(self, r: Response):
        self.response = r

    def get_response(self) -> Response:
        return self.response

    def _set_name(self, name: str) -> None:
        clean = str(name or "/").strip()
        if not clean.startswith("/"):
            clean = "/" + clean
        self.name = clean.rstrip("/") or "/"

    def get_name(self) -> str:
        return self.name

    def _set_type(self, type: EndpointType) -> None:
        self.request_type = type

    def get_type(self) -> EndpointType:
        return self.request_type

    def matches(self, path: str) -> bool:
        clean = str(path or "/").rstrip("/") or "/"
        return clean == self.get_name()

    def add_child(self, c: "EndpointEntity") -> None:
        self.childs.append(c)

    def has_childs(self) -> bool:
        return len(self.childs) > 0
