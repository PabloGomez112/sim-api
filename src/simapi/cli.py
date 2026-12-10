"""Punto de entrada de la aplicacion de escritorio SimAPI."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from sim_api.server import ServerManager

from .store import Store

APP_NAME = "SimAPI"
VERSION = "2.0.0"


def _source_root() -> Path | None:
    """Devuelve la raiz del repositorio cuando se ejecuta desde el codigo fuente."""
    root = Path(__file__).resolve().parents[2]
    if (root / "pyproject.toml").is_file() and (root / "src").is_dir():
        return root
    return None


def _is_windows() -> bool:
    return sys.platform == "win32"


def _is_macos() -> bool:
    return sys.platform == "darwin"


def _user_data_base() -> Path:
    """Carpeta base de datos de usuario segun el sistema operativo."""
    if _is_windows():
        base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
        return Path(base).expanduser() if base else (Path.home() / "AppData" / "Roaming")
    if _is_macos():
        return Path.home() / "Library" / "Application Support"
    base = os.environ.get("XDG_DATA_HOME")
    return Path(base).expanduser() if base else (Path.home() / ".local" / "share")


def _looks_like_foreign_absolute_path(path: Path) -> bool:
    """Detecta rutas absolutas de otro SO (p. ej. /home/... en Windows)."""
    text = str(path)
    if _is_windows():
        # Rutas POSIX absolutas no son validas como destino de datos en Windows.
        return text.startswith("/") and not text.startswith("//")
    # Rutas de unidad de Windows no son validas en sistemas POSIX.
    return bool(re.match(r"^[A-Za-z]:[\\/]", text)) or text.startswith("\\")


def default_data_dir() -> Path:
    """Carpeta de estado: ``data/`` en el repo o datos de usuario si esta instalado."""
    override = os.environ.get("SIMAPI_DATA_DIR")
    if override:
        candidate = Path(override).expanduser()
        if not _looks_like_foreign_absolute_path(candidate):
            return candidate
        # Si la ruta configurada pertenece a otro SO, usa la carpeta segura local.
        return _user_data_base() / "simapi"

    root = _source_root()
    if root is not None:
        candidate = root / "data"
        if not _looks_like_foreign_absolute_path(candidate):
            return candidate
        return _user_data_base() / "simapi"

    return _user_data_base() / "simapi"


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
                        help="Respalda y restaura los proyectos de ejemplo antes de arrancar.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser.parse_args(argv)


def _safe_data_dir(requested: str | Path) -> Path:
    """Devuelve una carpeta de datos valida para el SO actual."""
    candidate = Path(requested).expanduser()
    if _looks_like_foreign_absolute_path(candidate):
        fallback = _user_data_base() / "simapi"
        print(
            f"[SimAPI] Ruta de datos no compatible con este sistema ({candidate}). "
            f"Usando: {fallback}",
            file=sys.stderr,
        )
        return fallback
    try:
        return candidate.resolve()
    except OSError:
        # resolve() puede fallar con rutas raras; usar la ruta expandida.
        return candidate


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    data_dir = _safe_data_dir(args.data_dir)
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fallback = _user_data_base() / "simapi"
        print(
            f"[SimAPI] No se pudo usar la carpeta de datos {data_dir}: {exc}. "
            f"Usando: {fallback}",
            file=sys.stderr,
        )
        data_dir = fallback
        data_dir.mkdir(parents=True, exist_ok=True)
    state_file = data_dir / "state.json"

    if args.reset_state and state_file.exists():
        backup = state_file.with_suffix(".json.bak")
        state_file.replace(backup)
        print(f"[SimAPI] Estado anterior respaldado en {backup}")

    store = Store(data_dir, default_defaults_path())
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
