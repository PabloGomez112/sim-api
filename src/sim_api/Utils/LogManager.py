"""Utilidades de registro para el backend de SimAPI."""

from __future__ import annotations

from sim_api.Config import DEBUG_MODE, SOFTWARE_VERSION

TITLE_ART = """
 ____  _                   _    ____ ___ 
/ ___|(_)_ __ ___         / \\  |  _ \\_ _|
\\___ \\| | '_ ` _ \\ _____ / _ \\ | |_) | | 
 ___) | | | | | | |_____/ ___ \\|  __/| | 
|____/|_|_| |_| |_|    /_/   \\_\\_|  |___|
"""


def log_message(caller: str, message: str) -> None:
    print(f"{caller} : {message}")


def debug(caller: str, message: str) -> None:
    """Emite un mensaje solo si SIMAPI_DEBUG esta activo."""
    if DEBUG_MODE:
        log_message(caller, message)


def start_debug() -> None:
    print(TITLE_ART)
    log_message(__file__, "Starting the program. . .")
    log_message(__file__, f"SimApi - {SOFTWARE_VERSION}")
