#!/usr/bin/env python3
"""Lance mapkit depuis le dépôt, sans l'installer : `python3 cli.py render carte.json -o carte.png`.

Même chose que la commande `mapkit` d'un paquet installé (`pip install -e .`)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from mapkit.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
