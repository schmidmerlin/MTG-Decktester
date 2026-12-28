"""Validate the two cohorts and render standard reports without pooling them."""
import csv
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

from run_spellseeker_verified import ROOT, adapter, inputs

def load(p):
    return json.loads(p.read_text(encoding="utf8"))

def validate(path, ref, pool):
    cfg = load(path / "run.json")
    if cfg["status"] != "finished":
        raise ValueError("Incomplete exploration")
    selections = load(path / "selection.json")
    blocks = load(path / "blocks.json")
    paired = load(path / "plus_land/selection.json")
    if len(selections) != len(blocks) or len(paired) != len(blocks):
        raise ValueError("Missing paired blocks")
    land = adapter.base.is_land
    decks = {}
    for v in selections + paired:
        removed, added = set(v["removed"]), set(v["added"])
        if not removed <= ref or not added <= set(pool) or len(removed) != len(added):
            raise ValueError("Illegal swap")
        d = (ref - removed) | added
        if len(d) != 99 or v["id"] in decks: raise ValueError("Illegal deck or duplicate id")
        decks[v["id"]] = d
    for v, p in zip(selections, paired):
        a, b = decks[v["id"]], decks[p["id"]]
        if len(a-b) != 1 or len(b-a) != 1 or any(land(n) for n in a-b) or not all(land(n) for n in b-a):
            raise ValueError("Invalid +land pair")
    outcomes, seen, coverage = {}, set(), {n: Counter() for n in pool}
    for arm, file in (("free", path/"games.jsonl.gz"), ("plus", path/"plus_land/games.jsonl.gz")):
        rows = {}
        with gzip.open(file, "rt", encoding="utf8") as f:
            for line in f:
                r=json.loads(line); key=(r["variant"], r["seed"])
                if key in rows or r["variant"] not in decks: raise ValueError("Invalid game key")
                rows[key]=r["outcome"]
                if r["outcome"] not in ("win", "loss", "draw", "limit"):
                    raise ValueError("Unexpected outcome")
                if arm == "free" and r["outcome"] != "limit":
                    for n, a in r.get("access", {}).items():
                        if n in coverage and a and a["origin"] in ("opening", "normal", "extra"):
                            coverage[n]["drawn"]+=1
                            if a["turn"] <= 4: coverage[n]["t4"]+=1
        outcomes[arm]=Counter(rows.values())
        expected={v["id"] for v in (selections if arm=="free" else paired)}
        if {k[0] for k in rows} != expected: raise ValueError("Missing variants")
        for v,b in zip(selections,paired):
            ident=v["id"] if arm=="free" else b["id"]
            block=blocks[v["id"]]
            if sum(k[0]==ident for k in rows) != block["games"]: raise ValueError("Missing games")
        seen.add(frozenset((v["id"],s) for v in selections for (i,s) in rows if i == v["id"])
                 if arm=="free" else frozenset((v["paired_block"],s) for v in paired for (i,s) in rows if i == v["id"]))
    if len(seen) != 1: raise ValueError("Seeds not paired")
    low=[n for n,c in coverage.items() if c["drawn"]<100 or c["t4"]<40]
    if low: raise ValueError("Coverage not met: " + str(low))
    return cfg, outcomes, coverage

def main():
    path=Path(sys.argv[1]).resolve()
    _, ref, pool=inputs()
    cfg, outcomes, coverage=validate(path,ref,pool)
    (path/"validation.json").write_text(json.dumps(dict(status="passed", outcomes=outcomes,
        coverage=coverage, note="Paired arms have different decks; conditional card WR is descriptive."),
        ensure_ascii=False, indent=2)+"\n")
    poolfile=path/"report_pool.json"
    poolfile.write_text(json.dumps(dict(cards=[dict(name=n) for n in pool]),ensure_ascii=False))
    # The existing reporter reconstructs decks relative to the current reference.
    import run_current
    run_current.zones["Maindeck"]=sorted(ref)
    import report_randomswap
    for folder, out in ((path,path/"report_free"), (path/"plus_land",path/"report_plus_land")):
        sys.argv=["report_randomswap",str(folder),str(out),"--pool",str(poolfile)]
        report_randomswap.main()
    sys.path.insert(0, str(ROOT/"tools"))
    from report_validation import validate_report
    free = validate_report(path/"report_free", ref | set(pool) | {"Aragorn, the Uniter"}, pool, require_coverage=True)
    plus = validate_report(path/"report_plus_land", ref | set(pool) | {"Aragorn, the Uniter"}, pool)
    (path/"report_validation.json").write_text(json.dumps(dict(free=free, plus_land=plus), indent=2)+"\n")
    print("Validated", dict(outcomes))

if __name__ == "__main__":
    main()
