"""Constantes y utilidades compartidas del modelo de SimAPI.

Este modulo vive en el backend (``sim_api``) para que tanto los servidores
simulados como la interfaz de escritorio trabajen con las mismas definiciones
de metodos, estados y generacion de registros de ejemplo.
"""

from __future__ import annotations

from typing import Any

HTTP_METHODS = ("GET", "POST", "PUT", "DELETE")
FIELD_TYPES = ("String", "Int", "Float", "Date")
STATUS_CODES = (200, 201, 204, 400, 401, 403, 404)


def sample_object(entity: dict, index: int = 0) -> dict:
    """Genera un objeto de ejemplo a partir de los campos de una entidad."""
    obj: dict = {}
    fields = entity.get("fields") or []
    for pos, field in enumerate(fields):
        if not isinstance(field, dict):
            continue
        name = str(field.get("name") or "campo")
        ftype = field.get("type") if field.get("type") in FIELD_TYPES else "String"
        if name.lower() == "id":
            obj[name] = index + 1
        elif ftype == "Int":
            obj[name] = 10 + pos + index
        elif ftype == "Float":
            obj[name] = 99.5
        elif ftype == "Date":
            obj[name] = "2026-12-07"
        else:
            obj[name] = f"Ejemplo_{name}"
    return obj


def coerce_record(entity: dict, incoming: Any, index: int = 0) -> dict:
    """Construye un registro nuevo respetando el esquema de la entidad."""
    base = sample_object(entity, index)
    if isinstance(incoming, dict):
        base.update(incoming)
    return base
