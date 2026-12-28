"""Offline Aragorn B4 structure review using the existing package sample."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from card_roles import build_registry
from analyse_card_roles import roles
from analyse_color_contexts import oof, compare, CMD, write
from package_events import cast_contexts


# One-mana, one-mana-output accelerators. Scaling dorks are a separate group.
CHEAP = {"Avacyn's Pilgrim", "Birds of Paradise", "Delighted Halfling",
         "Elvish Mystic", "Fyndhorn Elves", "Llanowar Elves", "Noble Hierarch"}
SCALED = {"Bloom Tender", "Heronblade Elite", "Selvala, Heart of the Wilds"}


def read(run, registry):
    manifest = json.loads((run / "run.json").read_text())
    rows, boards, games = [], [], []
    for shard in manifest["shards"]:
        with gzip.open(run / shard, "rt") as f:
            for line in f:
                game = json.loads(line)
                if game["outcome"] not in ("win", "loss", "draw"):
                    continue
                seen = set()
                commander_cast = None
                commander_entered = False
                for e in game["events"]:
                    if e["kind"] == "entered" and e["card"] == CMD:
                        commander_entered = True
                prior_early = prior_scaled = False
                for e, board in cast_contexts(game["events"]):
                    name = e["card"]
                    if name in seen:
                        continue
                    if name == CMD:
                        commander_cast = e["turn"]
                    board_tags = set(t for n in board for t in roles(n, registry))
                    if CHEAP.intersection(board):
                        board_tags.add("cheap_mana")
                    if SCALED.intersection(board):
                        board_tags.add("scaled_mana")
                    row = dict(game=game["game_id"], card=name, turn=e["turn"],
                        number=e["number"], creatures=e["creatures"], power=e["power"],
                        lands=e["lands"], win=int(game["outcome"] == "win"),
                        commander=CMD in board, tags=roles(name, registry),
                        board_tags=board_tags, prior_early=prior_early, prior_scaled=prior_scaled,
                        alarm="Intruder Alarm" in board)
                    if name in CHEAP:
                        row["tags"] = row["tags"] | {"cheap_mana"}
                    if name in SCALED:
                        row["tags"] = row["tags"] | {"scaled_mana"}
                    rows.append(row)
                    boards.append(board)
                    seen.add(name)
                    tags = roles(name, registry)
                    prior_early |= name in CHEAP
                    prior_scaled |= name in SCALED
                games.append(dict(win=int(game["outcome"] == "win"),
                                  cast=commander_cast is not None, entered=commander_entered,
                                  commander_turn=commander_cast))
    return rows, boards, games


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    reg = build_registry()
    rows, boards, games = read(a.run, reg)
    pred = oof(rows)
    a.out.mkdir(parents=True, exist_ok=False)
    out = []
    groups = ("ramp", "mana_creature", "cheap_mana", "scaled_mana",
              "draw", "tutor", "interaction", "counter", "stax", "combat", "finisher", "engine", "commander", "intruder")
    scenarios = {
        "commander on board": [r["commander"] for r in rows],
        "early mana creature on board": ["cheap_mana" in r["board_tags"] for r in rows],
        "early mana creature cast earlier": [r["prior_early"] for r in rows],
        "scaled mana creature on board": ["scaled_mana" in r["board_tags"] for r in rows],
        "scaled mana creature cast earlier": [r["prior_scaled"] for r in rows],
        "Intruder Alarm on board": [r["alarm"] for r in rows],
        "draw permanent on board": ["draw" in r["board_tags"] for r in rows],
        "stax on board": ["stax" in r["board_tags"] for r in rows],
        "cast turn 1-3": [r["turn"] <= 3 for r in rows],
        "cast turn 7+": [r["turn"] >= 7 for r in rows],
    }
    for group in groups:
        selected = [group in r["tags"] for r in rows]
        for scenario, condition in scenarios.items():
            result = compare(rows, pred, selected, condition, group + " / " + scenario)
            out.append(dict(group=group, scenario=scenario, **{k:v for k,v in result.items() if k!="context"}))
    write(a.out / "group_scenarios.csv", out)
    timing = []
    for name in ("Esper Sentinel", "The Queen of Dale", "Beast Whisperer", "The One Ring",
                 "Mentor of the Meek", "Chulane, Teller of Tales", CMD):
        for lo, hi, label in ((1,3,"T1-3"), (4,6,"T4-6"), (7,99,"T7+")):
            sub = [(r,p) for r,p in zip(rows,pred) if r["card"]==name and lo<=r["turn"]<=hi]
            if not sub: continue
            timing.append(dict(card=name, window=label, games=len(sub), wins=sum(r["win"] for r,_ in sub),
                wr=round(sum(r["win"] for r,_ in sub)/len(sub),6),
                mean_residual=round(sum(r["win"]-p for r,p in sub)/len(sub),6),
                commander_present=sum(r["commander"] for r,_ in sub)))
    write(a.out / "card_timing.csv", timing)
    timing_contrasts = []
    for name in ("Esper Sentinel", "The Queen of Dale", "Beast Whisperer", "The One Ring",
                 "Mentor of the Meek", "Chulane, Teller of Tales"):
        selected = [r["card"] == name and (r["turn"] <= 3 or r["turn"] >= 7) for r in rows]
        late = [r["turn"] >= 7 for r in rows]
        timing_contrasts.append(compare(rows, pred, selected, late, name + " / T7+ vs T1-3"))
    write(a.out / "timing_contrasts.csv", timing_contrasts)
    colour = []
    for lo,hi,label in ((1,3,"T1-3"),(4,6,"T4-6"),(7,99,"T7+")):
        sub = [r for r in rows if "Creature" in reg[r["card"]]["types"] and r["card"]!=CMD and lo<=r["turn"]<=hi]
        c = Counter(len(reg[r["card"]]["colors"]) for r in sub)
        colour.append(dict(window=label, casts=len(sub), mono=c[1], multicolour=sum(v for k,v in c.items() if k>=2),
                           colourless=c[0], mean_colours=round(sum(k*v for k,v in c.items())/len(sub),3)))
    write(a.out / "creature_colours.csv", colour)
    summary = {}
    for key in ("cast", "entered"):
        summary[key] = {}
        for flag in (False,True):
            selected = [g for g in games if g[key]==flag]
            summary[key][str(flag)] = dict(games=len(selected),wins=sum(g["win"] for g in selected))
    (a.out / "commander_games.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
