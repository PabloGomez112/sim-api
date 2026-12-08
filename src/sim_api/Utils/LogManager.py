import os

SOFTWARE_VERSION = "0.1.0"
TITLE_ART = """
 ____  _                   _    ____ ___ 
/ ___|(_)_ __ ___         / \\  |  _ \\_ _|
\\___ \\| | '_ ` _ \\ _____ / _ \\ | |_) | | 
 ___) | | | | | | |_____/ ___ \\|  __/| | 
|____/|_|_| |_| |_|    /_/   \\_\\_|  |___|
"""


def start_debug():
    print(TITLE_ART)
    log_message(__file__, "Starting the program. . .")
    log_message(__file__, f"SimApi -  {SOFTWARE_VERSION}")

def log_message(caller: str, message: str):
    print(caller, " :", message)

start_debug()
