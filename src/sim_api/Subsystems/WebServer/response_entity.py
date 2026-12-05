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

Archivo encargado de definir la clase de Response y todas sus variantes
Estas seran utilizadas para que el endpoint pueda decidir que devolver en cada peticion




Autor: Pablo Gomez
Creado: 2026-11-30
"""




class Response():
    def __init__(self, response_type: tuple, body):
        self._set_type(response_type)
        self._set_body(body)
    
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
    



class ResponseJson(Response):    
    def __init__(self, body):
        super().__init__(("Content-Type:", "application/json"), body)

class ResponseHtml(Response):
    def __init__(self, body):
        super().__init__(("Content-Type:", "text/html; charset=utf-8"), body)
