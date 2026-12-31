"""Gated, budgeted B3 exploration. Defaults to a readiness report."""
import argparse
import csv
import json
import hashlib
from html import escape
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from .audit import HERE
from .pool_review import zones, data, inventory, select
from .strategy import StrategicPilot
from .pool_cards import PoolCards
from .development_policy import DevelopmentPolicy
from .card_decisions import CardDecisionPolicy
from .qualify_pool import qualified_candidates
from . import run_b3
from tools.pool_readiness import check_pool


class PoolPilot(CardDecisionPolicy, DevelopmentPolicy, PoolCards, StrategicPilot):
    """Pool data adapter. Card behavior must be implemented and validated separately."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data.update(data())


def candidates():
    return qualified_candidates()


def readiness():
    root = HERE.parents[1]
    main = zones()["Commander"] + zones()["Maindeck"]
    return check_pool(root, main + candidates(), [
        "projects/gandalf/pilot_validation.json",
        "projects/gandalf/pool_validation.json"])


def observations(game, names):
    seen = {k: set() for k in ("drawn", "played", "t4")}
    for e in game["events"]:
        n = e.get("card")
        if n not in names:
            continue
        if e["event"] == "access" and e.get("source_kind",
                "natural" if e.get("source") == "opening" else "") in ("natural", "fetch"):
            seen["drawn"].add(n)
            if e.get("own_turn", 999) <= 4:
                seen["t4"].add(n)
        if e["event"] in ("cast", "land"):
            seen["played"].add(n)
    return seen


def check_run_identity(out, seed, budget, resume):
    files = sorted(HERE.glob("*.py")) + [HERE / name for name in (
        "deck_baseline.txt", "foreign_reference.txt", "foreign_oracle.json",
        "oracle.json", "pool_validation.json", "pilot_validation.json",
        "pool_qualification.json")]
    identity = dict(seed=seed, budget=budget, files={
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    marker = out / "run_identity.json"
    if resume:
        if not marker.exists() or json.loads(marker.read_text()) != identity:
            raise ValueError("Cannot resume with a different pilot, pool or run configuration")
    else:
        marker.write_text(json.dumps(identity, indent=2) + "\n")


def execute(out, budget, seed, resume=False):
    if not 1 <= budget <= 5000:
        raise ValueError("Total budget must be 1–5000")
    ready = readiness()
    if not ready["ready"]:
        raise RuntimeError("Pool is not behaviorally validated")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=resume)
    check_run_identity(out, seed, budget, resume)
    z = zones()
    main = z["Maindeck"]
    side = candidates()
    commander = z["Commander"]
    counts = {n: {k: [0, 0] for k in ("drawn", "played", "t4", "overall")} for n in commander + main + side}
    outcomes = Counter()
    blocks = []
    total = 0
    def needs():
        return {n for n in side if counts[n]["drawn"][0] < 100 or counts[n]["t4"][0] < 40}
    if resume:
        checkpoint = out / "blocks.json"
        if not checkpoint.exists():
            checkpoint = out / "recovered_blocks.json"
        blocks = json.loads(checkpoint.read_text())
        by_id = {b["id"]: b for b in blocks}
        with (out / "games.jsonl").open() as existing:
            for line in existing:
                g = json.loads(line)
                if g["seed"] != seed + total or g["seat"] != total % 4:
                    raise ValueError("Incompatible seed schedule")
                b = by_id[g["block"]]
                present = (set(main)-set(b["removed"])) | set(b["added"]) | set(commander)
                if any(not set(g[k]) <= present for k in ("drawn", "played", "t4")):
                    raise ValueError("Invalid recovered observations")
                outcome = g["outcome"]
                outcomes[outcome] += 1
                if outcome != "limit":
                    for n in present:
                        counts[n]["overall"][0] += 1
                        counts[n]["overall"][1] += outcome == "win"
                    for kind in ("drawn", "played", "t4"):
                        for n in g[kind]:
                            counts[n][kind][0] += 1
                            counts[n][kind][1] += outcome == "win"
                total += 1
        if total > budget:
            raise ValueError("Existing games exceed budget")
    with (out / "games.jsonl").open("a" if resume else "w") as f:
        while total < budget and needs():
            v = select(main, side, seed + len(blocks), size=10, needs=needs())
            block = dict(id=len(blocks), added=v["added"], removed=v["removed"], games=0)
            draws = 0
            selected = dict(z, Maindeck=v["main"])
            with patch.object(run_b3, "deck", return_value=selected):
                while total < budget and block["games"] < 300 and draws < 2 * len(v["added"]):
                    g = run_b3.game(seed + total, total % 4, PoolPilot)
                    outcome = g["outcome"]
                    if outcome not in ("win", "loss", "draw", "limit"):
                        raise RuntimeError("Unexpected outcome: " + outcome)
                    present = set(main) - set(v["removed"]) | set(v["added"])
                    seen = observations(g, present | set(commander))
                    if outcome != "limit":
                        for n in present | set(commander):
                            counts[n]["overall"][0] += 1
                            counts[n]["overall"][1] += outcome == "win"
                        for kind, names in seen.items():
                            for n in names:
                                counts[n][kind][0] += 1
                                counts[n][kind][1] += outcome == "win"
                        draws += len(seen["drawn"] & set(v["added"]))
                    record = dict(seed=seed+total, seat=total % 4, block=block["id"],
                        outcome=outcome, **{k: sorted(s) for k,s in seen.items()})
                    f.write(json.dumps(record, separators=(",", ":"))+"\n")
                    outcomes[outcome] += 1
                    total += 1
                    block["games"] += 1
            block["mean_added_drawn"] = draws / len(v["added"])
            blocks.append(block)
            f.flush()
            (out / "blocks.json").write_text(json.dumps(blocks, indent=2)+"\n")
    rows = []
    for n in dict.fromkeys(commander + main + side):
        row = dict(card=n, origin="commander" if n in commander else "main" if n in main else "candidate")
        for key, (number, wins) in counts[n].items():
            row.update({key+"_n":number, key+"_wins":wins,
                        key+"_wr":100*wins/number if number else ""})
        rows.append(row)
    for key in ("drawn", "played", "t4"):
        ranked = sorted({r[key+"_wr"] for r in rows if r[key+"_n"] >= 20}, reverse=True)
        ranks = {v: i+1 for i,v in enumerate(ranked)}
        for r in rows:
            r[key+"_rank"] = ranks.get(r[key+"_wr"], "") if r[key+"_n"] >= 20 else ""
    for r in rows:
        ranks = [r[k+"_rank"] for k in ("drawn", "played", "t4")]
        r["rank_sum"] = sum(ranks) if all(ranks) else ""
    with (out / "cards.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    def cell(row, key):
        value = row[key+"_wr"]
        return "–" if value == "" else f'{value:.1f}% ({row[key+"_n"]})'
    body = "".join("<tr><td>"+escape(r["card"])+"</td><td>"+r["origin"]+"</td>"+
        "".join("<td>"+cell(r,k)+"</td>" for k in ("drawn","played","t4"))+"</tr>" for r in rows)
    (out / "report.html").write_text('<!doctype html><meta charset="utf-8"><title>Gandalf B3</title>'
        '<style>body{font:15px system-ui;margin:2rem}td,th{padding:.4rem;border-bottom:1px solid #ccc;text-align:left}</style>'
        '<h1>Gandalf B3</h1><p>WR und Anzahl gültiger Partien. Bedingte WR sind keine kausalen Effekte.</p>'
        '<table><tr><th>Karte</th><th>Zone</th><th>Drawn</th><th>Played</th><th>T4</th></tr>'+body+'</table>')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    hashes = {p.name: sha(p) for p in sorted(HERE.glob("*.py"))}
    for name in ("deck_baseline.txt", "foreign_reference.txt", "foreign_oracle.json",
                 "oracle.json", "pool_validation.json", "pilot_validation.json"):
        hashes[name] = sha(HERE / name)
    (out / "manifest.json").write_text(json.dumps(dict(bracket="B3", seed=seed,
        budget=budget, games=total, outcomes=dict(outcomes), blocks=blocks, source_sha256=hashes,
        profiles="balanced", pilot="PoolPilot", max_games_per_block=300,
        selection_note="Constrained selection throughout; development-first pilot and qualified pool.",
        undercovered=sorted(needs()), status="complete" if not needs() else "budget_limited"),
        indent=2, ensure_ascii=False)+"\n")
    from .render_pool_report import render
    render(out)
    return dict(games=total, outcomes=dict(outcomes), undercovered=len(needs()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--execute", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--budget", type=int, default=5000)
    p.add_argument("--seed", type=int, default=970000)
    a = p.parse_args()
    if not 1 <= a.budget <= 5000:
        p.error("Budget must be 1–5000")
    if a.execute:
        if not a.out:
            p.error("--out required")
        print(json.dumps(execute(a.out, a.budget, a.seed, resume=a.resume), indent=2))
    else:
        print(json.dumps(readiness(), indent=2))


if __name__ == "__main__":
    main()
