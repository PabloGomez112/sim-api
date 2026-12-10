"""Compatibilidad historica: el motor de servidores vive en ``sim_api``.

Se mantiene este modulo para que importaciones antiguas como
``from simapi.mock_server import ServerManager`` sigan funcionando.
"""

from sim_api.http_handler import (
    CORS_HEADERS,
    MASKED_FIELDS,
    STATUS_LABELS,
    mask_record,
    match_route,
)
from sim_api.server import MockServer as MockServer
from sim_api.server import ProjectServer as ProjectServer
from sim_api.server import ServerManager as ServerManager

__all__ = [
    "CORS_HEADERS",
    "MASKED_FIELDS",
    "MockServer",
    "ProjectServer",
    "STATUS_LABELS",
    "ServerManager",
    "mask_record",
    "match_route",
]
