"""Compatibility import for historical runners. Policy lives with the deck."""
import sys
from pathlib import Path

_deck_dir = str(Path(__file__).resolve().parents[2] / "projects" / "aragorn")
if _deck_dir not in sys.path:
    sys.path.insert(0, _deck_dir)
from aragorn_policy import AragornPolicy06
