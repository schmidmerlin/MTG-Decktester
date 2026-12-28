"""Run adaptive free exploration and a matched additional-land arm on the Spellseeker deck."""
import argparse
import gzip
import json
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_randomswaps import ROOT, adapter, setup, check_pool
from block_sampling import execute_blocks
from simulation_fingerprint import model_fingerprint, run_fingerprint

START = 2031000000

def inputs():
    setup()
    original = set(adapter.base.engine.original_main)
    reference = (original - {"Aura Shards", "Heronblade Elite"}) | {"Jeska's Will", "Spellseeker"}
    data = json.loads((ROOT / "projects/aragorn/sequential_deferred_pool.json").read_text())
    pool = set(data["deferred"] + data["other_unselected"] + data["removed_in_sequence"]
               + ["Heronblade Elite"] + data["land_options_proposed"]) - reference
    assert len(reference) == 99 and not reference & pool
    return original, reference, sorted(pool)

def translated(v):
    original = set(adapter.base.engine.original_main)
    reference = (original - {"Aura Shards", "Heronblade Elite"}) | {"Jeska's Will", "Spellseeker"}
    deck = (reference - set(v["removed"])) | set(v["added"])
    if len(deck) != 99:
        raise ValueError("Invalid deck size")
    return dict(id=v["id"], removed=sorted(original-deck), added=sorted(deck-original))

def task(job):
    bracket, v, seed = job
    return adapter.base.engine.task((bracket, translated(v), seed))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--resume-plus", action="store_true", help="Reuse completed free arm from this run")
    a = p.parse_args()
    if not 1 <= a.workers <= 16: p.error("workers must be 1–16")
    original, ref, pool = inputs()
    validation = check_pool(ROOT, [*pool, "Jeska's Will", "Spellseeker"],
                            ["tools/card_rules_registry.json", "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]: raise RuntimeError(json.dumps(validation))
    land = adapter.base.is_land
    if not any(land(n) for n in pool): raise ValueError("No additional land")
    settings = dict(method="adaptive free swaps plus matched extra land", threshold=2, batch=4,
                    drawn_target=100, t4_target=40, swaps=5, max_games=20000,
                    selection_seed=20261232, seed_start=START)
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    manifest = dict(schema=1, models={"B4": model}, settings=settings, validation=validation,
                    reference_deck=sorted(ref), pool=pool,
                    run_sha256=run_fingerprint(model["model_sha256"], pool,
                                               dict(start=START), settings))
    if a.resume_plus:
        cfg = json.loads((a.out / "run.json").read_text())
        if cfg["status"] != "finished" or cfg["reference_deck"] != sorted(ref) or cfg["pool"] != pool:
            raise ValueError("Incompatible free arm")
    else:
        cfg = execute_blocks(a.out, sorted(ref), pool, 5, land, task, a.workers, manifest,
                         20261232, START, threshold=2, batch=4, max_games=20000,
                         land_protected=False)
    if cfg["status"] != "finished":
        raise RuntimeError("Exploration incomplete: " + str(cfg["remaining"]))
    # Replay each block with a single extra land; same game indices as the free arm.
    selections = json.loads((a.out / "selection.json").read_text())
    blocks = json.loads((a.out / "blocks.json").read_text())
    rng = random.Random(20261233)
    extra, jobs = [], []
    offset = 0
    for v, block in zip(selections, blocks):
        deck = (ref - set(v["removed"])) | set(v["added"])
        lands = sorted(n for n in (set(pool) | ref) if land(n) and n not in deck)
        if not lands: raise ValueError("No unused land for paired block")
        incoming = rng.choice(lands)
        outgoing = rng.choice(sorted(n for n in deck if not land(n)))
        new = (deck - {outgoing}) | {incoming}
        paired = dict(id=len(selections)+len(extra), removed=sorted(ref-new), added=sorted(new-ref),
                      paired_block=v["id"], extra_in=incoming, extra_out=outgoing)
        extra.append(paired)
        jobs.extend(("B4", paired, START+offset+j) for j in range(block["games"]))
        offset += block["games"]
    plus = a.out / "plus_land"
    plus.mkdir()
    (plus / "selection.json").write_text(json.dumps(extra, ensure_ascii=False, indent=2))
    counts = Counter()
    with Pool(a.workers) as workers, gzip.open(plus / "games.jsonl.gz", "wt", encoding="utf8") as f:
        for result in workers.imap(task, jobs, chunksize=1):
            if result["outcome"] == "error": raise RuntimeError(result.get("error"))
            counts[result["outcome"]] += 1
            f.write(json.dumps(result, ensure_ascii=False, separators=(",", ":"))+"\n")
    (plus / "run.json").write_text(json.dumps(dict(status="finished", outcomes=dict(counts),
        reference_deck=sorted(ref), settings=settings, model=model,
        parent_run_sha256=cfg["run_sha256"]), ensure_ascii=False, indent=2))
    print("Finished", offset, "games per arm", dict(counts), flush=True)

if __name__ == "__main__":
    main()
