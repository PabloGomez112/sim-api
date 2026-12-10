"""Registro de endpoints para el servidor manual de SimAPI."""

from __future__ import annotations

import threading
from typing import List

from sim_api.Subsystems.WebServer.endpoint_entity import EndpointEntity
from sim_api.Subsystems.WebServer.response_entity import Response
from sim_api.Utils.endpoint_types import EndpointType


class EndpointRegistry:
    """Registro singleton de endpoints compartido por el handler y el servidor.

    Se mantiene el comportamiento de singleton por compatibilidad con el
    ejemplo original, pero los metodos son seguros para usarse desde varios
    hilos.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.endpoints = list()
            cls._instance._lock = threading.RLock()
        return cls._instance

    def add_endpoint(self, name: str, req_type: EndpointType, response: Response) -> EndpointEntity:
        """Agrega un endpoint a la lista de endpoints activos."""
        with self._lock:
            new_endpoint = EndpointEntity(name, req_type, response)
            self.endpoints.append(new_endpoint)
            return new_endpoint

    def remove_endpoint(self, name: str) -> bool:
        with self._lock:
            for index, endpoint in enumerate(self.endpoints):
                if endpoint.get_name() == str(name):
                    self.endpoints.pop(index)
                    return True
        return False

    def clear(self) -> None:
        with self._lock:
            self.endpoints.clear()

    def find(self, path: str) -> EndpointEntity | None:
        with self._lock:
            for endpoint in self.endpoints:
                if endpoint.matches(path):
                    return endpoint
        return None

    def get_endpoints(self) -> List[EndpointEntity]:
        with self._lock:
            return list(self.endpoints)
