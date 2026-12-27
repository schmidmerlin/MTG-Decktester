"""Run the supplied Aragorn list with the legacy B4 pilot.

The legacy simulation remains heuristic. This adapter adds Flare's defensive
response and reads the project deck rather than the historical input.
"""
import argparse
import hashlib
import json
import random
import os
import sys
import traceback
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / "baseline_v06/engine"
sys.path.insert(0, str(ENGINE))
import aragorn_main

deck_path = ROOT / "projects/aragorn/deck.txt"
zones = {}
zone = None
for line in deck_path.read_text(encoding="utf8").splitlines():
    if line.startswith("[") and line.endswith("]"):
        zone = line[1:-1]
        zones[zone] = []
    elif line.startswith("1 "):
        zones[zone].append(line[2:])
assert zones["Commander"] == ["Aragorn, the Uniter"]
assert len(zones["Maindeck"]) == len(set(zones["Maindeck"])) == 99
aragorn_main.MAIN_DECK = tuple(zones["Maindeck"])

_cwd = Path.cwd()
os.chdir(ENGINE)  # Legacy imports read slots.txt relative to the engine.
try:
    import bridge
    from dual import Four, PLANS
finally:
    os.chdir(_cwd)
from sim import typ, spellcols, landopt, iscre, ACCEL, cmd

FLARE = "Flare of Fortitude"
old_options = bridge.Hero.options
old_defend = bridge.Hero.defend
old_pull = Four.pull
old_legal = Four.legal
old_damage = bridge.Hero.damage
old_push = Four.push
old_factors = bridge.Hero.factors


def factors(g, permanent, output):
    # Yavimaya grants Cradle a separate green mana ability even on an empty board.
    if permanent["n"] == "Gaea's Cradle" and not g.creatures() and g.has("Yavimaya, Cradle of Growth"):
        from collections import Counter
        return [Counter() for _ in output]
    return old_factors(g, permanent, output)


bridge.Hero.factors = factors


def sacrifices(g):
    return [p for p in g.creatures() if not p["token"] and "W" in spellcols(p["n"])]


def flare_payment(g):
    plan = g.payment(FLARE)
    if plan:
        return plan, None
    options = sacrifices(g)
    if not options:
        return None, None
    tax = int(g.has("Thalia, Guardian of Thraben"))
    # Sacrifice is an additional cost. Recalculate mana with each candidate
    # absent, since Cradle and other mana sources depend on the battlefield.
    for sacrifice in sorted(options, key=lambda p: (g.iskey(p), g.effective_power(p))):
        index = g.board.index(sacrifice)
        g.board.pop(index)
        try:
            plan = g.paycost((tax, [], []))
        finally:
            g.board.insert(index, sacrifice)
        if plan:
            return plan, sacrifice
    return None, None


def options(g, kind, ps, des=False):
    opts = old_options(g, kind, ps, des)
    if (kind == "spot" or des) and FLARE in g.hand:
        plan, sacrifice = flare_payment(g)
        if plan:
            opts[FLARE] = {p["id"] for p in ps}
    return opts


def defend(g, ps, opts, i):
    if FLARE not in opts:
        return old_defend(g, ps, opts, i)
    # Prefer an existing cheaper suitable response when available.
    other = {k: v for k, v in opts.items() if k != FLARE}
    if other:
        return old_defend(g, ps, other, i)
    plan, sacrifice = flare_payment(g)
    if not plan:
        return None, set()
    if sacrifice:
        g.board.remove(sacrifice)
        if sacrifice["n"]!=cmd:g.grave.append(sacrifice["n"])
    g.pay(plan)
    g.hand.remove(FLARE)
    g.cast_log.append((g.turn, FLARE))
    g.cast_triggers(FLARE)
    t = g.table
    t.mirror()
    t.flare_life = g.life
    t.flare_hex = {x.uid for x in t.pieces(0)}
    t.shields.update(t.flare_hex)
    g.rescue(FLARE, [p for p in ps if p in g.board])
    t.note("flare_resolved", card=FLARE, alternative=bool(sacrifice))
    return FLARE, opts[FLARE]


def pull(t):
    key = (t.round, t.active)
    if getattr(t, "_flare_turn", None) != key:
        t._flare_turn = key
        t.flare_hex = set()
        t.flare_life = None
    return old_pull(t)


def legal(t, x, mode, actor):
    if t.owner(x) == 0 and actor != 0 and x.uid in getattr(t, "flare_hex", set()):
        return False
    return old_legal(t, x, mode, actor)


def damage(g, d, commander=False):
    life = getattr(g.table, "flare_life", None)
    old_damage(g, d, commander)
    if life is not None:
        g.life = life


def push(t):
    old_push(t)
    if getattr(t, "flare_life", None) is not None:
        t.g.life = t.flare_life
        t.players[0].life = t.flare_life


bridge.Hero.options = options
bridge.Hero.defend = defend
bridge.Hero.damage = damage
Four.pull = pull
Four.push = push
Four.legal = legal


def one(j):
    seed = 25100000 + 8 * (j // 4) + j % 4
    pod = random.Random(26000000 + j).choices(list(PLANS), weights=[v[0] for v in PLANS.values()], k=3)
    try:
        t = Four(seed, pod)
        t.stop_on_pilot_loss = True
        t.roundtrip()
        outcome = "win" if t.winner == 0 else "loss" if t.winner not in (None, -1) else "draw" if t.winner == -1 else "limit"
        names = [zones["Commander"][0]] + list(zones["Maindeck"])
        records = {n: dict(access=None, played=None) for n in names}
        for e in t.log:
            event = e["event"]
            n = e.get("card")
            rnd = e["round"]
            if event == "keep":
                for card in e["cards"]:
                    records[card]["access"] = [1, "opening"]
            if event == "drawcard" and n in records and records[n]["access"] is None:
                records[n]["access"] = [rnd, "turn"]
            if event in ("castcard", "drop") and n in records and records[n]["played"] is None:
                records[n]["played"] = rnd
        specs = {n: dict(name=n, kind="land" if landopt(n) else "ramp" if n in ACCEL else
                         "unit" if iscre(n) else "protect" if n == FLARE else "utility",
                         is_land=bool(landopt(n)), is_ramp=n in ACCEL and not landopt(n),
                         is_unit=iscre(n), origin="existing") for n in names}
        return dict(seed=seed, seat=t.g.seat, outcome=outcome, round=t.round, route=t.reason,
                    records=records, swap_log=dict(schema=1, cohort=COHORT, conditions=CONDITIONS,
                    deck_slots=names, card_specs=specs, pod=pod))
    except Exception:
        return dict(seed=seed, seat=j%4, outcome="error", error=traceback.format_exc())


# Conservative model identity includes installed project rules and policies.
sys.path.insert(0, str(ROOT / "tools"))
from simulation_fingerprint import model_fingerprint
_MODEL = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4",
                           dict(adapter="run_current", metrics="draw tracking v1"))
CONDITIONS = dict(bracket="B4", scenario="reference", sampling="weighted",
                  deck_sha256=hashlib.sha256(json.dumps(zones["Maindeck"]).encode()).hexdigest(),
                  code_sha256=_MODEL["model_sha256"], schema=2)
COHORT = hashlib.sha256(json.dumps(CONDITIONS, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=300)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.games <= 300:
        parser.error("1–300 games")
    with args.out.open("x", encoding="utf8") as f, Pool(4) as pool:
        for game in pool.imap(one, range(args.games)):
            f.write(json.dumps(game) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
