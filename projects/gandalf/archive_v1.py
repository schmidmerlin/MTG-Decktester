"""Archive a completed V1 run without retaining the full N300 event stream."""
import argparse
import hashlib
import json
from pathlib import Path
from .audit import HERE
from .run_b3 import deck
from .report import write


def archive(raw, dest, diagnostics=None):
    write(raw, dest, "Gandalf Legendary Aggro V1 B3")
    zones = deck()
    names = list(dict.fromkeys(zones["Commander"] + zones["Maindeck"]))
    index = {name: i for i, name in enumerate(names)}
    with raw.open() as source, (dest / "cohort.jsonl").open("w") as target:
        for line in source:
            game = json.loads(line)
            seen = {key: set() for key in ("drawn", "played", "t4")}
            for event in game["events"]:
                name = event.get("card")
                if name not in index:
                    continue
                if event["event"] == "access" and event.get("source_kind",
                        "natural" if event.get("source") == "opening" else "") == "natural":
                    seen["drawn"].add(index[name])
                    if event.get("own_turn", 999) <= 4:
                        seen["t4"].add(index[name])
                if event["event"] in ("cast", "land"):
                    seen["played"].add(index[name])
            row = {key: game.get(key) for key in ("seed", "seat", "outcome", "round", "reason")}
            row.update({key: sorted(value) for key, value in seen.items()})
            target.write(json.dumps(row, separators=(",", ":")) + "\n")
    if diagnostics:
        with diagnostics.open() as source, (dest / "diagnostics.jsonl").open("w") as target:
            for i, line in enumerate(source):
                if i == 3:
                    break
                target.write(line)
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    files = list(HERE.glob("*.py")) + [HERE / n for n in (
        "deck.txt", "oracle.json", "pilot_validation.json", "roles.csv")]
    manifest = dict(label="Gandalf Legendary Aggro V1 B3", games=300, seed_start=920000,
                    seed_end=920299, seat="i % 4", pilot="strategic", profiles="balanced",
                    raw_sha256=sha(raw), card_index=names,
                    source_sha256={p.name: sha(p) for p in sorted(files)})
    (dest / "run.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--diagnostics", type=Path)
    args = parser.parse_args()
    archive(args.raw, args.destination, args.diagnostics)
