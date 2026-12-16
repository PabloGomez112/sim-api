#!/usr/bin/env python3
"""SimAPI — entorno local de simulacion REST para escritorio.

Uso:
    python3 app.py                  # abre la ventana de escritorio
    python3 app.py --no-welcome     # omite el asistente visual inicial
    python3 app.py --reset-state    # respalda el estado y arranca con un proyecto vacio
    python3 app.py --data-dir ./data

La aplicacion usa Tkinter y la biblioteca estandar de Python. El backend de
servidores simulados vive en el paquete ``sim_api`` (carpeta ``src/``) y la
interfaz de escritorio en ``simapi``. El proyecto se puede instalar con
``pip install .`` y ejecutar con el comando ``simapi``.
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR / "src"

# Permite ejecutar directamente desde el repositorio sin instalar el paquete.
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from simapi.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
