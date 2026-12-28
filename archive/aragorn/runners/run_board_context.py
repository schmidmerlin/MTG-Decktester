"""Fixed-deck B3/B4 baseline with scoped board observations."""
import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import run_accepted_exploratory as adapter
import bridge
from board_context import BoardContext, observe_board, observe_removals
from simulation_fingerprint import model_fingerprint

FOCUS = {"Bloom Tender", "Aragorn and Arwen, Wed", "Lavinia, Azorius Renegade",
         "Intruder Alarm", "Aragorn, the Uniter"}
MAIN = list(adapter.base.engine.original_main)
COMMANDER = "Aragorn, the Uniter"
BASE = dict(id=-1, removed=[], added=[])


def game(job):
    bracket, index = job
    events = []
    def emit(e):
        event = e["event"]
        if event == "pay":
            sources = [s for s in e.get("sources", []) if s["name"] in FOCUS]
            if sources:
                events.append(dict(event=event, turn=e["after"]["turn"], sources=sources))
        elif event in ("cast", "enter_cre", "remove"):
            card = e.get("card")
            if card in FOCUS:
                before = e.get("before") or e["after"]
                events.append(dict(event=event, card=card, turn=e["after"]["turn"],
                                   board=[p["name"] for p in before["board"] if not p["land"]],
                                   commander=before["commander_present"],
                                   mode=e.get("mode"), cause=e.get("cause")))
    recorder = BoardContext(COMMANDER, emit)
    try:
        with observe_board(bridge.Hero, recorder), observe_removals(bridge.Adapter, recorder):
            r = adapter.base.engine.task((bracket, BASE, index))
        if r["outcome"] not in ("win", "loss", "draw"):
            return dict(bracket=bracket, index=index, outcome=r["outcome"], error=r.get("error"))
        cards = {}
        for name, rec in r["records"].items():
            access = r["access"].get(name)
            played = rec.get("played")
            if access is not None or played is not None:
                cards[name] = dict(access=access, played=played)
        return dict(bracket=bracket, index=index, seed=r["seed"], outcome=r["outcome"],
                    round=r["round"], cards=cards, focus=events)
    except Exception:
        import traceback
        return dict(bracket=bracket, index=index, outcome="error", error=traceback.format_exc())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--bracket", choices=["B3", "B4", "both"], default="both")
    p.add_argument("--start", type=int, default=100000)
    p.add_argument("--budget", type=int, default=40000)
    p.add_argument("--draws", type=int, default=1000)
    p.add_argument("--early", type=int, default=150)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--batch", type=int, default=100)
    a = p.parse_args()
    if min(a.budget, a.draws, a.early, a.workers, a.batch) < 1 or a.workers > 8 or a.start < 0:
        p.error("Invalid limits")
    brackets = ["B3", "B4"] if a.bracket == "both" else [a.bracket]
    if len(MAIN) != 99 or len(set(MAIN)) != 99:
        p.error("Invalid mainboard")
    a.out.mkdir(parents=True, exist_ok=False)
    settings = dict(method="fixed deck board context", draws=a.draws, early=a.early,
                    budget=a.budget, start=a.start, batch=a.batch, commander=COMMANDER,
                    focus=sorted(FOCUS), workers=a.workers)
    manifest = dict(status="running", settings=settings, mainboard=MAIN,
                    models={b:model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py",b,settings)
                            for b in brackets}, counts={})
    def save():
        (a.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    save()
    totals = {b:Counter() for b in brackets}
    drawn = {b:Counter() for b in brackets}
    early = {b:Counter() for b in brackets}
    try:
        with gzip.open(a.out / "games.jsonl.gz", "xt", encoding="utf8") as f, Pool(a.workers) as pool:
            for offset in range(0, a.budget, a.batch):
                active = [b for b in brackets if not all(drawn[b][n] >= a.draws and early[b][n] >= a.early for n in MAIN)]
                if not active:
                    break
                jobs = ((b, a.start + i) for i in range(offset, min(offset+a.batch,a.budget)) for b in active)
                for r in pool.imap(game, jobs, chunksize=2):
                    b = r["bracket"]
                    totals[b][r["outcome"]] += 1
                    f.write(json.dumps(r, separators=(",", ":")) + "\n")
                    if r["outcome"] not in ("win", "loss", "draw"):
                        continue
                    for n, c in r["cards"].items():
                        ac = c["access"]
                        if ac and ac["origin"] in ("opening", "normal", "extra"):
                            drawn[b][n] += 1
                            if ac["turn"] <= 4:
                                early[b][n] += 1
                f.flush()
                manifest["counts"] = {b:dict(totals[b]) for b in brackets}
                save()
                if any(totals[b]["error"] for b in brackets):
                    raise RuntimeError("Technical errors recorded, stopping after batch")
        manifest["status"] = "finished"
    except BaseException:
        manifest["status"] = "interrupted"
        raise
    finally:
        manifest["coverage"] = {b:{n:dict(drawn=drawn[b][n], early=early[b][n]) for n in MAIN} for b in brackets}
        manifest["undercovered"] = {b:[n for n in MAIN if drawn[b][n] < a.draws or early[b][n] < a.early] for b in brackets}
        manifest["counts"] = {b:dict(totals[b]) for b in brackets}
        save()
    print(json.dumps(dict(counts=manifest["counts"], undercovered={b:len(v) for b,v in manifest["undercovered"].items()})))


if __name__ == "__main__":
    main()
