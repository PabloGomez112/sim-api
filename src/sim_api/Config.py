"""Configuracion global del backend de SimAPI."""

from __future__ import annotations

import os

SOFTWARE_VERSION = "2.0.0"

# El modo de depuracion se activa con SIMAPI_DEBUG=1 para no ensuciar la
# salida de la aplicacion de escritorio.
DEBUG_MODE = os.environ.get("SIMAPI_DEBUG", "").strip().lower() in {"1", "true", "yes", "on"}
