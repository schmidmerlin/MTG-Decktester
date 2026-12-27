"""Run current Aragorn against B3 with the same legacy pilot as run_current."""
import argparse
import hashlib
import json
import random
import sys
import traceback
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import run_current as common
from bridge import Adapter
from b3 import Table, sample_profiles, calibrated


class Three(Adapter, Table):
    def __init__(self, seed, pod, hero_class=None):
        super().__init__(seed, pod, hero_class=hero_class)
        for player in self.players:
            player.extra_draws = 0

    pull = common.pull
    push = common.push
    legal = common.legal


def one(j):
    seed = 25100000 + 8 * (j // 4) + j % 4
    pod = sample_profiles(26000000 + j, calibrated())[1:]
    try:
        t = Three(seed, pod)
        t.stop_on_pilot_loss = True
        t.roundtrip()
        outcome = ("win" if t.winner == 0 else "loss" if t.winner not in (None, -1)
                   else "draw" if t.winner == -1 else "limit")
        names = [common.zones["Commander"][0]] + list(common.zones["Maindeck"])
        records = {n: dict(access=None, played=None) for n in names}
        for e in t.log:
            n, rnd, event = e.get("card"), e["round"], e["event"]
            if event == "keep":
                for card in e["cards"]:
                    records[card]["access"] = [1, "opening"]
            if event == "drawcard" and n in records and records[n]["access"] is None:
                records[n]["access"] = [rnd, "turn"]
            if event in ("castcard", "drop") and n in records and records[n]["played"] is None:
                records[n]["played"] = rnd
        specs = {n: dict(name=n, kind="land" if common.landopt(n) else
                         "ramp" if n in common.ACCEL else "unit" if common.iscre(n) else
                         "protect" if n == common.FLARE else "utility",
                         is_land=bool(common.landopt(n)),
                         is_ramp=n in common.ACCEL and not common.landopt(n),
                         is_unit=common.iscre(n), origin="existing") for n in names}
        return dict(seed=seed, seat=t.g.seat, outcome=outcome, round=t.round, route=t.reason,
                    records=records, swap_log=dict(schema=1, cohort=COHORT, conditions=CONDITIONS,
                                                  deck_slots=names, card_specs=specs, pod=pod))
    except Exception:
        return dict(seed=seed, seat=j % 4, outcome="error", error=traceback.format_exc())


CONDITIONS = dict(bracket="B3", scenario="reference", sampling="calibrated",
                  deck_sha256=common.CONDITIONS["deck_sha256"],
                  code_sha256=hashlib.sha256((common.CONDITIONS["code_sha256"] +
                      Path(__file__).read_text()).encode()).hexdigest(), schema=1)
COHORT = hashlib.sha256(json.dumps(CONDITIONS, sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.games <= 300:
        p.error("1–300 games")
    counts = Counter()
    with a.out.open("x", encoding="utf8") as f, Pool(4) as pool:
        for result in pool.imap(one, range(a.games)):
            counts[result["outcome"]] += 1
            f.write(json.dumps(result) + "\n")
    print(dict(counts))
    if counts["error"]:
        sys.exit(1)
