"""Paired exploration of Gandalf deck lists with one unchanged pilot and B3 model."""
import argparse
import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from . import run_b3
from .audit import HERE, oracle
from .strategy import StrategicPilot
from .pilot_combat import CombatAwarePilot

SWAPS = [
    ("Kwain, Itinerant Meddler", "Jori En, Ruin Diver"),
    ("Sygg, River Guide", "Gale, Waterdeep Prodigy"),
    ("Sygg, Wanderwine Wisdom", "Wizard's Staff"),
    ("Savage Beating", "Roaming Throne"),
    ("Insurrection", "Boros Charm"),
    ("Wheel of Fortune", "Swan Song"),
    ("Tolarian Winds", "Talisman of Conviction"),
    ("High Tide", "Talisman of Creativity"),
]


HYBRID_SWAPS = [
    ("Alania, Divergent Storm", "Kykar, Wind's Fury"),
    ("Azami, Lady of Scrolls", "Raff, Weatherlight Stalwart"),
    ("Mana Drain", "Smothering Tithe"),
    ("Improvisation Capstone", "Path of the Pyromancer"),
    ("Double Vision", "Great Train Heist"),
    ("Thousand-Year Storm", "Surge to Victory"),
    ("Urza's Ruinous Blast", "Akroma's Will"),
    ("Mana Sculpt", "Boros Charm"),
]


def lists():
    active = run_b3.deck()
    v1 = read_main(HERE / "deck_v1_legendary_aggro.txt")
    base = v1.copy()
    for out, incoming in SWAPS:
        assert base.count(out) == 1 and incoming not in base
        base[base.index(out)] = incoming
    data = oracle()
    assert len(base) == 99 and len(set(base)) == 98  # two Islands
    assert all(k in data and data[k]["legalities"]["commander"] == "legal"
               and set(data[k]["color_identity"]) <= set("WUR") for k in base)
    def zones(main):
        return dict(active, Maindeck=main)
    original = read_main(HERE / "deck_baseline.txt")
    def hybrid(n):
        cards = original.copy()
        for out, incoming in HYBRID_SWAPS[:n]:
            assert cards.count(out) == 1 and incoming not in cards
            cards[cards.index(out)] = incoming
        assert all(k in data and data[k]["legalities"]["commander"] == "legal"
                   and set(data[k]["color_identity"]) <= set("WUR") for k in cards)
        return zones(cards)
    variants = {"v1": zones(v1), "candidate": zones(base), "original": zones(original),
                "hybrid4": hybrid(4), "hybrid8": hybrid(8)}
    for i, (out, incoming) in enumerate(HYBRID_SWAPS[:4]):
        cards = original.copy()
        cards[cards.index(out)] = incoming
        variants["swap" + str(i+1)] = zones(cards)
    cards = original.copy()
    for i in (0, 3):
        out, incoming = HYBRID_SWAPS[i]
        cards[cards.index(out)] = incoming
    variants["kykar_path"] = zones(cards)
    variants["original_combat"] = zones(original.copy())
    return variants


def read_main(path):
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    from deck_project import read_deck
    return read_deck(path)["Maindeck"]


def metrics(g):
    events = g["events"]
    casts = [e for e in events if e["event"] == "cast"]
    triggers = [e for e in events if e["event"] == "gandalf_resolve"]
    return dict(outcome=g["outcome"], round=g["round"],
                gandalf_resolves=len(triggers),
                gandalf_casts=sum(e.get("chosen") is not None for e in triggers),
                free_casts=sum(bool(e.get("free")) for e in casts),
                casts=Counter(e.get("card", "") for e in casts),
                lands=sum(e["event"] == "land" for e in events))


def run(names, start, games, dest):
    variants = lists()
    dest.mkdir(parents=True, exist_ok=False)
    counts = {n: Counter() for n in names}
    pairs = []
    with (dest / "pairs.jsonl").open("w") as f:
        for i in range(games):
            seed, seat = start+i, i % 4
            pair = dict(seed=seed, seat=seat)
            for name in names:
                with patch.object(run_b3, "deck", return_value=variants[name]):
                    g = run_b3.game(seed, seat, CombatAwarePilot if name == "original_combat" else StrategicPilot)
                m = metrics(g)
                pair[name] = m
                counts[name][m["outcome"]] += 1
            pairs.append(pair)
            f.write(json.dumps(pair, separators=(",", ":"))+"\n")
    summary = {}
    for name in names:
        c = counts[name]
        decided = c["win"]+c["loss"]+c["draw"]
        summary[name] = dict(outcomes=dict(c), decided=decided,
                            wr=100*c["win"]/decided if decided else None,
                            mean_gandalf_resolves=sum(p[name]["gandalf_resolves"] for p in pairs)/games,
                            mean_gandalf_casts=sum(p[name]["gandalf_casts"] for p in pairs)/games)
    (dest / "summary.json").write_text(json.dumps(dict(start=start, games=games,
        pilot="strategic except original_combat", profiles="balanced", variants=summary, swaps=SWAPS, hybrid_swaps=HYBRID_SWAPS), indent=2)+"\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--variants", nargs="+", choices=("v1", "candidate", "original", "hybrid4", "hybrid8", "swap1", "swap2", "swap3", "swap4", "kykar_path", "original_combat"),
                   default=["v1", "candidate", "original"])
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--games", type=int, default=80)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.games <= 300 or len(set(a.variants)) != len(a.variants):
        p.error("Use 1–300 games and distinct variants")
    print(json.dumps(run(a.variants, a.seed, a.games, a.out), indent=2))
