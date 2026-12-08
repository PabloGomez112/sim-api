import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from sim_api.main import main

if __name__ == "__main__":
    main()
