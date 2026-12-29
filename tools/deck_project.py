"""Load a deck project and its explicit adapter for small reference runs."""
import argparse
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

from simulation_fingerprint import model_fingerprint, run_fingerprint
from simulation_runner import execute

ROOT = Path(__file__).resolve().parents[1]
ZONES = ("Commander", "Maindeck", "Testboard", "Excluded")


def read_deck(path):
    zones = {}
    current = None
    for line in path.read_text(encoding="utf8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            if current not in ZONES or current in zones:
                raise ValueError("Invalid or repeated zone: " + current)
            zones[current] = []
            continue
        match = re.fullmatch(r"(\d+) (.+)", line)
        if current is None or not match or int(match[1]) < 1:
            raise ValueError("Invalid deck line: " + line)
        zones[current].extend([match[2]] * int(match[1]))
    if set(zones) != set(ZONES):
        raise ValueError("All four zones are required")
    if len(zones["Commander"]) != 1 or len(zones["Maindeck"]) != 99:
        raise ValueError("This adapter interface requires one commander and 99 main cards")
    return zones


def load_adapter(root, deck):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", deck):
        raise ValueError("Invalid deck id")
    path = root / "projects" / deck / "reference_adapter.py"
    if not path.is_file():
        raise ValueError("Missing project adapter: " + str(path))
    # Keep the module importable by name in multiprocessing workers.
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("deck_adapter_" + deck, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if not callable(getattr(module, "prepare", None)) or not callable(getattr(module, "task", None)):
        raise ValueError("Adapter must expose prepare and task")
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deck", required=True)
    parser.add_argument("--bracket", choices=("B3", "B4"), required=True)
    parser.add_argument("--games", type=int, default=1)
    parser.add_argument("--seed-start", type=int, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.games <= 300 or args.seed_start < 0:
        parser.error("Use 1–300 games and a nonnegative seed index")
    if args.execute and not args.out:
        parser.error("--execute requires --out")
    adapter = load_adapter(ROOT, args.deck)
    zones = read_deck(ROOT / "projects" / args.deck / "deck.txt")
    validation = adapter.prepare(ROOT, zones)
    if not isinstance(validation, dict) or validation.get("ready") is not True:
        parser.error("Adapter not ready: " + json.dumps(validation))
    policy = f"projects/{args.deck}/reference_adapter.py"
    model = model_fingerprint(ROOT, args.deck, policy, args.bracket,
                              {"mode": "unchanged_reference", "adapter": validation})
    schedule = dict(start=args.seed_start, games=args.games)
    manifest = dict(model=model, seed_schedule=schedule, validation=validation,
                    run_sha256=run_fingerprint(model["model_sha256"], [], schedule,
                                               {"games": args.games}))
    if not args.execute:
        print(json.dumps({"status": "plan_only", "validation": validation,
                          "model_sha256": model["model_sha256"]}, indent=2))
        return
    jobs = ((args.bracket, dict(id=-1, removed=[], added=[]), i)
            for i in range(args.seed_start, args.seed_start + args.games))
    counts = execute(args.out, jobs, adapter.task, 1, manifest)
    print(counts)
    if counts.get("error"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
