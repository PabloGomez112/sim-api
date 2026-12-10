"""Ejemplo minimo del backend de SimAPI.

Ejecuta un servidor en http://127.0.0.1:7777/hello con un endpoint GET.
"""

from __future__ import annotations

import json

from sim_api import WebServer
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry
from sim_api.Subsystems.WebServer.response_entity import ResponseJson
from sim_api.Utils.endpoint_types import EndpointType


def main(port: int = 7777) -> None:
    registry = EndpointRegistry()
    registry.clear()
    json_data = {"message": "Hello World!"}
    registry.add_endpoint("hello", EndpointType.GET, ResponseJson(json.dumps(json_data)))

    server = WebServer(port, registry=registry)
    print(f"SimAPI escuchando en {server.url}/hello")
    try:
        server.start_server()
    except KeyboardInterrupt:
        server.stop_server()


if __name__ == "__main__":
    main()
