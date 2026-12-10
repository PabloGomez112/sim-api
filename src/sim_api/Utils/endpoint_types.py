from enum import Enum


class EndpointType(Enum):
    """Verbós HTTP aceptados por el registro manual de endpoints."""

    GET = 1
    POST = 2
    PATCH = 3
    PUT = 4
    UPDATE = 5  # Alias historico de PUT.
    DELETE = 6


METHOD_ALIASES = {"UPDATE": "PUT"}
