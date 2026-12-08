#!/usr/bin/env python3
"""SimAPI — entorno local de simulacion REST para escritorio.

Uso:
    python3 app.py                  # abre la ventana de escritorio
    python3 app.py --no-welcome     # omite el asistente visual inicial
    python3 app.py --reset-state    # restaura los proyectos de ejemplo
    python3 app.py --data-dir ./data

La aplicacion usa Tkinter y la biblioteca estandar de Python. No abre el
navegador: toda la interfaz vive en una ventana nativa.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from simapi.desktop_app import run_desktop  # noqa: E402
from simapi.mock_server import ServerManager  # noqa: E402
from simapi.store import Store  # noqa: E402

APP_NAME = "SimAPI"
VERSION = "2.0.0"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SimAPI: entorno de escritorio para simular servidores REST.",
    )
    parser.add_argument("--host", default="127.0.0.1",
                        help="Interfaz de red de los mocks (por defecto 127.0.0.1).")
    parser.add_argument("--data-dir", default=str(BASE_DIR / "data"),
                        help="Carpeta del estado persistido.")
    parser.add_argument("--no-welcome", action="store_true",
                        help="Omite el asistente de configuracion visual inicial.")
    parser.add_argument("--reset-state", action="store_true",
                        help="Respalda y restaura los proyectos de ejemplo antes de arrancar.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data_dir = Path(args.data_dir).expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    state_file = data_dir / "state.json"

    if args.reset_state and state_file.exists():
        backup = state_file.with_suffix(".json.bak")
        state_file.replace(backup)
        print(f"[SimAPI] Estado anterior respaldado en {backup}")

    store = Store(data_dir, BASE_DIR / "simapi" / "defaults.json")
    manager = ServerManager(store, host=args.host)
    manager.reconcile()

    print("")
    print("  +--------------------------------------------------------------+")
    print("  |  SimAPI  ·  Entorno local de simulacion REST (Escritorio)    |")
    print("  +--------------------------------------------------------------+")
    print("  Interfaz:  ventana de escritorio (Tkinter)")
    print(f"  Estado:    {state_file}")
    print("  Backend:   Python 3 · biblioteca estandar · sin dependencias")
    print("")

    runtime = manager.status()
    for project in store.snapshot()["projects"]:
        info = runtime.get(project["id"], {})
        if info.get("running"):
            print(f"  [mock] {project['name']}: http://{args.host}:{info['port']}")
        elif info.get("error"):
            print(f"  [mock] {project['name']}: DETENIDO — {info['error']}")
        else:
            print(f"  [mock] {project['name']}: detenido (puerto {project['port']})")
    print("")

    try:
        return run_desktop(store, manager, host=args.host, show_welcome=not args.no_welcome)
    finally:
        print("[SimAPI] Listo. Hasta luego.")


if __name__ == "__main__":
    raise SystemExit(main())
