"""SimAPI: entorno de escritorio para simular servidores REST locales (Python)."""

from __future__ import annotations

__version__ = "2.0.0"

__all__ = ["__version__", "main", "run_desktop"]


def main() -> int:
    from .cli import main as _main

    return _main()


def run_desktop(*args, **kwargs):
    from .desktop_app import run_desktop as _run_desktop

    return _run_desktop(*args, **kwargs)
