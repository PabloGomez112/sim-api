"""Lanzador de desarrollo equivalente a ``python app.py``.

Se mantiene para quien prefiera ejecutar desde la carpeta ``src``.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from simapi.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
