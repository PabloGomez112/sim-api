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

Handler compatible para el registro manual de endpoints.

Autor: Pablo Gomez
Creado: 2026-11-30
"""

from sim_api.http_handler import make_registry_handler
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry

# Handler de compatibilidad: usa el registro singleton global.
RequestHandler = make_registry_handler(EndpointRegistry())
