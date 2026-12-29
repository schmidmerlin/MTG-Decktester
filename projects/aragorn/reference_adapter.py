"""Reference-only bridge to the existing Aragorn game path.

This does not replace the established swap workflow or establish new-card
readiness. The legacy pilot remains heuristic.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def engine():
    tests = str(ROOT / "projects/aragorn/tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
    import run_accepted_exploratory
    return run_accepted_exploratory.base.engine


def prepare(root, zones):
    pilot = engine()
    if zones["Commander"] != ["Aragorn, the Uniter"]:
        return {"ready": False, "reason": "Unexpected commander"}
    if tuple(zones["Maindeck"]) != tuple(pilot.original_main):
        return {"ready": False, "reason": "Game input differs from project deck"}
    return {"ready": True, "scope": "existing unchanged legacy Aragorn pilot",
            "limitations": "Heuristic pilot; no new-card validation implied"}


def task(job):
    return engine().task(job)
