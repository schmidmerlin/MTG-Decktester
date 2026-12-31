"""Archive a fresh replay of the selected list and compare paired results."""
import argparse
import hashlib
import json
from collections import Counter
from .audit import HERE
from . import run_b3
from .report import write
from .strategy import StrategicPilot


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--games", type=int, default=300)
    a = p.parse_args()
    from pathlib import Path
    dest = Path(a.out)
    if not 1 <= a.games <= 300:
        p.error("Use 1–300 games")
    dest.mkdir(parents=True, exist_ok=False)
    raw = dest / "raw.jsonl"
    counts = Counter()
    with raw.open("w") as f, (dest / "diagnostics.jsonl").open("w") as diag:
        for i in range(a.games):
            game = run_b3.game(a.seed+i, i % 4, StrategicPilot)
            counts[game["outcome"]] += 1
            line = json.dumps(game, separators=(",", ":"))+"\n"
            f.write(line)
            if i < 3:
                diag.write(line)
    write(raw, dest, "Gandalf Original Restored B3")
    zones = run_b3.deck()
    names = list(dict.fromkeys(zones["Commander"] + zones["Maindeck"]))
    idx = {n: i for i, n in enumerate(names)}
    with raw.open() as f, (dest / "cohort.jsonl").open("w") as out:
        for line in f:
            g = json.loads(line)
            seen = {k: set() for k in ("drawn", "played", "t4")}
            for e in g["events"]:
                n = e.get("card")
                if n not in idx:
                    continue
                if e["event"] == "access" and e.get("source_kind",
                    "natural" if e.get("source") == "opening" else "") == "natural":
                    seen["drawn"].add(idx[n])
                    if e.get("own_turn", 999) <= 4:
                        seen["t4"].add(idx[n])
                if e["event"] in ("cast", "land"):
                    seen["played"].add(idx[n])
            row = {k: g.get(k) for k in ("seed", "seat", "outcome", "round", "reason")}
            row.update({k: sorted(v) for k, v in seen.items()})
            out.write(json.dumps(row, separators=(",", ":"))+"\n")
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    files = list(HERE.glob("*.py")) + [HERE / n for n in (
        "deck.txt", "oracle.json", "pilot_validation.json", "roles.csv")]
    manifest = dict(label="Gandalf Original Restored B3", games=a.games,
        seed_start=a.seed, seed_end=a.seed+a.games-1, seat="i % 4",
        pilot="strategic", profiles="balanced", raw_sha256=sha(raw),
        card_index=names, source_sha256={p.name: sha(p) for p in sorted(files)})
    (dest / "run.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n")
    raw.unlink()
    print(dict(counts))


if __name__ == "__main__":
    main()
