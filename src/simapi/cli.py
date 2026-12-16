"""Punto de entrada de la aplicacion de escritorio SimAPI."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from sim_api.server import ServerManager

from .export import build_document, format_for_path, write_document
from .store import Store

APP_NAME = "SimAPI"
VERSION = "2.0.0"


def _source_root() -> Path | None:
    """Devuelve la raiz del repositorio cuando se ejecuta desde el codigo fuente."""
    root = Path(__file__).resolve().parents[2]
    if (root / "pyproject.toml").is_file() and (root / "src").is_dir():
        return root
    return None


def default_data_dir() -> Path:
    """Carpeta de estado: ``data/`` en el repo o datos de usuario si esta instalado."""
    override = os.environ.get("SIMAPI_DATA_DIR")
    if override:
        return Path(override).expanduser()

    root = _source_root()
    if root is not None:
        return root / "data"

    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "simapi"


def default_defaults_path() -> Path | None:
    """El paquete incluye ``defaults.json``; ``None`` deja que Store lo resuelva."""
    return None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="simapi",
        description="SimAPI: entorno de escritorio para simular servidores REST.",
    )
    parser.add_argument("--host", default="127.0.0.1",
                        help="Interfaz de red de los mocks (por defecto 127.0.0.1).")
    parser.add_argument("--data-dir", default=str(default_data_dir()),
                        help="Carpeta del estado persistido (o variable SIMAPI_DATA_DIR).")
    parser.add_argument("--no-welcome", action="store_true",
                        help="Omite el asistente de configuracion visual inicial.")
    parser.add_argument("--reset-state", action="store_true",
                        help="Respalda el estado actual y arranca con un proyecto vacio.")
    parser.add_argument("--export", metavar="RUTA",
                        help="Exporta solo el proyecto activo como documento legible "
                             "(.json o .md) y termina sin abrir la interfaz.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    data_dir = Path(args.data_dir).expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    state_file = data_dir / "state.json"

    if args.reset_state and state_file.exists():
        backup = state_file.with_suffix(".json.bak")
        state_file.replace(backup)
        print(f"[SimAPI] Estado anterior respaldado en {backup}")

    store = Store(data_dir, default_defaults_path())

    if args.export:
        state = store.snapshot()
        active_id = state.get("activeProjectId")
        project = next(
            (p for p in state["projects"] if p["id"] == active_id),
            state["projects"][0],
        )
        document = build_document(
            project,
            host=args.host,
            language=state.get("language", "es"),
            app_version=VERSION,
        )
        try:
            target = write_document(document, args.export)
        except OSError as exc:
            print(
                f"[SimAPI] No se pudo exportar: {type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
            return 1
        fmt = "Markdown" if format_for_path(target) == "markdown" else "JSON"
        print(
            f"[SimAPI] Documentacion del proyecto «{project['name']}» "
            f"exportada en {target} ({fmt})."
        )
        return 0

    manager = ServerManager(store, host=args.host)
    manager.reconcile()

    print("")
    print("  +--------------------------------------------------------------+")
    print("  |  SimAPI  ·  Entorno local de simulacion REST (Escritorio)    |")
    print("  +--------------------------------------------------------------+")
    print("  Interfaz:  ventana de escritorio (Tkinter)")
    print(f"  Estado:    {state_file}")
    print("  Backend:   paquete sim_api · biblioteca estandar · sin dependencias")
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
        from .desktop_app import run_desktop
    except ModuleNotFoundError as exc:
        manager.shutdown()
        if exc.name == "tkinter":
            print("[SimAPI] Falta Tkinter. Instala python3-tk para abrir la interfaz.", file=sys.stderr)
            return 2
        raise

    try:
        return run_desktop(store, manager, host=args.host, show_welcome=not args.no_welcome)
    finally:
        print("[SimAPI] Listo. Hasta luego.")


if __name__ == "__main__":
    raise SystemExit(main())
