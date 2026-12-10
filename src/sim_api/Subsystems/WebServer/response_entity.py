#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Pablo Gomez
# SPDX-License-Identifier: MIT
#
# Licensed under the MIT License. See the LICENSE file in the project root
# for the full license text.

"""
response_entity.py

Archivo encargado de definir la clase de Response y todas sus variantes.
Estas se utilizan para que el endpoint decida que devolver en cada peticion.

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from __future__ import annotations

from typing import Any


class Response:
    def __init__(self, response_type: tuple, body: Any, status: int = 200):
        self._set_type(response_type)
        self._set_body(body)
        self.status = int(status)

    def _set_type(self, response_type):
        self.response_type = response_type

    def _set_body(self, body):
        self.body = body

    def get_type(self):
        return self.response_type

    def get_type_key(self):
        return self.response_type[0]

    def get_type_value(self):
        return self.response_type[1]

    def get_body(self):
        return self.body

    def to_headers(self) -> dict[str, str]:
        key = self.get_type_key().rstrip(":")
        return {key: self.get_type_value()}


class ResponseJson(Response):
    def __init__(self, body: Any, status: int = 200):
        super().__init__(("Content-Type", "application/json; charset=utf-8"), body, status)


class ResponseHtml(Response):
    def __init__(self, body: Any, status: int = 200):
        super().__init__(("Content-Type", "text/html; charset=utf-8"), body, status)


class ResponseText(Response):
    def __init__(self, body: Any, status: int = 200):
        super().__init__(("Content-Type", "text/plain; charset=utf-8"), body, status)
