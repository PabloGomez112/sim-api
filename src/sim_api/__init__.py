"""SimAPI backend: servidores REST locales para desarrollo de frontends.

El paquete expone dos APIs:

* ``ServerManager`` + ``MockServer``: servidores por proyecto con enrutado,
  memoria, CORS y seguridad (usado por la aplicacion de escritorio).
* ``WebServer`` + ``EndpointRegistry``: servidor sencillo para registrar
  endpoints manualmente desde un script.
"""

from sim_api.Config import SOFTWARE_VERSION
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry
from sim_api.Subsystems.WebServer.endpoint_entity import EndpointEntity
from sim_api.Subsystems.WebServer.response_entity import (
    Response,
    ResponseHtml,
    ResponseJson,
    ResponseText,
)
from sim_api.Subsystems.WebServer.web_handler import RequestHandler
from sim_api.Subsystems.WebServer.web_server import WebServer
from sim_api.server import MockServer, ProjectServer, ServerManager
from sim_api.Utils.endpoint_types import EndpointType

__version__ = SOFTWARE_VERSION

__all__ = [
    "EndpointEntity",
    "EndpointRegistry",
    "EndpointType",
    "MockServer",
    "ProjectServer",
    "RequestHandler",
    "Response",
    "ResponseHtml",
    "ResponseJson",
    "ResponseText",
    "ServerManager",
    "WebServer",
    "__version__",
]
