"""Save compact, per-game evidence for the three reported metrics."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from .audit import HERE, ROOT
from .run_b3 import deck


def write(raw, diagnostic, dest, pilot="baseline"):
    sys.path.insert(0, str(ROOT))
    from tools.simulation_fingerprint import model_fingerprint
    dest.mkdir(parents=True, exist_ok=True)
    z = deck()
    names = z["Commander"] + z["Maindeck"] + z["Testboard"]
    ids = {n: i for i, n in enumerate(names)}
    with (dest / "cohort.jsonl").open("w") as out:
        for line in raw.open():
            g = json.loads(line)
            seen = {"drawn": set(), "played": set(), "t4": set()}
            for e in g.get("events", []):
                n = e.get("card")
                if n not in ids:
                    continue
                if e["event"] == "access" and e.get("source_kind", "natural" if e.get("source") == "opening" else "") == "natural":
                    seen["drawn"].add(ids[n])
                    if e.get("own_turn", 999) <= 4:
                        seen["t4"].add(ids[n])
                if e["event"] in ("cast", "land"):
                    seen["played"].add(ids[n])
            row = {k: g.get(k) for k in ("seed", "seat", "outcome", "round", "reason")}
            row.update({k: sorted(v) for k, v in seen.items()})
            out.write(json.dumps(row, separators=(",", ":"))+"\n")
    with (dest / "diagnostics.jsonl").open("w") as out:
        for line in diagnostic.open():
            g = json.loads(line)
            events = [e for e in g["events"] if e["event"] in
                      ("gandalf_resolve", "cast", "land", "answer", "transform", "copy_spell")]
            out.write(json.dumps(dict(seed=g["seed"], seat=g["seat"], outcome=g["outcome"], events=events),
                                 separators=(",", ":"))+"\n")
    fp = model_fingerprint(ROOT, "gandalf", "projects/gandalf/spell_policy.py", "B3",
                           dict(games=300, seed=920000, seats="i % 4", profiles="balanced", pilot=pilot))
    run = dict(games=300, pilot=pilot, seed_start=920000, seed_end=920299, seats="i % 4",
               profiles="balanced", model_sha256=fp["model_sha256"],
               raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),
               card_index=names, metric_notes="Indices reference card_index. Each card counts once per game. Limits excluded from WR denominators.",
               command=f"python3 -m projects.gandalf.run_b3 --pilot {pilot} --games 300 --seed 920000 --out /tmp/gandalf_b3.jsonl")
    (dest / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False)+"\n")
    (dest / "model_sources.json").write_text(json.dumps(fp["sources"], indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("diagnostic", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--pilot", choices=("baseline", "strategic"), default="baseline")
    a = p.parse_args()
    write(a.raw, a.diagnostic, a.dest, a.pilot)
