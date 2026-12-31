"""Prepare the B3 candidate pool without approving unverified game paths."""
import csv
from functools import lru_cache
import json
import random
import sys
from pathlib import Path
from .audit import HERE, oracle

# Relevant entries from the official 14 December 2026 Commander list.
GC = set("""Enlightened Tutor
Smothering Tithe
Teferi's Protection
Fierce Guardianship
Force of Will
Gifts Ungiven
Gamble
Intuition
Mana Drain
Mystical Tutor
Narset, Parter of Veils
Gamble
Jeska's Will
Underworld Breach
Chrome Mox
Lion's Eye Diamond
Mox Amber""".splitlines())
FAST_GC = {"Chrome Mox", "Lion's Eye Diamond", "Mox Amber"}
EXTRA_TURNS = {"Capture of Jingzhou", "Karn's Temporal Sundering", "Nexus of Fate",
               "Temporal Manipulation", "Time Stretch", "Time Warp"}
# Intentional two-card wins are prohibited in this B3 pool.
COMBOS = ({"Curiosity", "Niv-Mizzet, the Firemind"},
          {"Curiosity", "Niv-Mizzet, Parun"},
          {"Niv-Mizzet, the Firemind", "Niv-Mizzet, Visionary"},
          {"Niv-Mizzet, Parun", "Niv-Mizzet, Visionary"})


def zones():
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    from deck_project import read_deck
    return read_deck(HERE / "deck_baseline.txt")


@lru_cache(maxsize=1)
def data():
    cards = oracle()
    foreign = json.loads((HERE / "foreign_oracle.json").read_text())
    cards.update({k.split(" // ")[0]: v for k, v in foreign.items()})
    return cards


def legal_deck(main):
    s = set(main)
    return (len(main) == 99 and len(s) == 99
            and len(s & GC) <= 3 and not s & FAST_GC
            and len(s & EXTRA_TURNS) <= 1
            and not any(pair <= s for pair in COMBOS))


def inventory():
    z, d = zones(), data()
    main = set(z["Maindeck"] + z["Commander"])
    side = set(z["Testboard"])
    foreign = set((HERE / "foreign_reference.txt").read_text().splitlines())
    rows = []
    for n in sorted(main | side | foreign):
        card = d.get(n)
        if not card:
            reason = "Oracle fehlt"
        elif card["legalities"]["commander"] != "legal":
            reason = "Commander illegal"
        elif set(card["color_identity"]) - set("WUR"):
            reason = "Farbidentität"
        elif n in FAST_GC:
            reason = "B3 Permanent Fast Mana"
        else:
            reason = ""
        rows.append(dict(card=n, original_main=n in main, original_side=n in side,
                         foreign=n in foreign, gc=n in GC,
                         type_line=card["type_line"] if card else "",
                         eligible=not reason, exclusion=reason,
                         status="baseline" if n in main else "unverified"))
    return rows


def select(main, candidates, seed, size=10, needs=None):
    """Choose without replacement, enforcing B3 limits on the resulting list."""
    if not legal_deck(main) or set(main) & set(candidates):
        raise ValueError("Invalid baseline or overlapping candidates")
    if not 1 <= size <= min(len(main), len(candidates)):
        raise ValueError("Invalid swap size")
    rng = random.Random(seed)
    needs = set(candidates) if needs is None else set(needs)
    for _ in range(1000):
        priority = [n for n in candidates if n in needs]
        rest = [n for n in candidates if n not in needs]
        rng.shuffle(priority)
        rng.shuffle(rest)
        added = []
        for n in priority + rest:
            trial = set(added) | {n}
            if len(trial & GC) > 3 or len(trial & EXTRA_TURNS) > 1 or any(c <= trial for c in COMBOS):
                continue
            added.append(n)
            if len(added) == size:
                break
        if len(added) != size:
            continue
        incoming = set(added)
        forced = set()
        for combo in COMBOS:
            if combo & incoming:
                forced.update((combo & set(main)) - incoming)
        if incoming & EXTRA_TURNS:
            forced.update(set(main) & EXTRA_TURNS)
        available_gc = list((set(main) & GC) - forced)
        available_gc.sort()
        rng.shuffle(available_gc)
        excess = len((set(main) - forced | incoming) & GC) - 3
        forced.update(available_gc[:max(0, excess)])
        if len(forced) > size:
            continue
        removed = sorted(forced) + rng.sample([n for n in main if n not in forced], size-len(forced))
        result = [n for n in main if n not in removed] + added
        if legal_deck(result):
            return dict(added=added, removed=removed, main=result)
    raise ValueError("No legal swap found")


def select_legacy(main, candidates, seed, size=10, needs=None):
    """Choose without replacement, enforcing B3 limits on the resulting list."""
    if not legal_deck(main) or set(main) & set(candidates):
        raise ValueError("Invalid baseline or overlapping candidates")
    rng = random.Random(seed)
    needs = set(candidates) if needs is None else set(needs)
    priority = [n for n in candidates if n in needs]
    rest = [n for n in candidates if n not in needs]
    for _ in range(1000):
        rng.shuffle(priority)
        rng.shuffle(rest)
        added = (priority + rest)[:size]
        removed = rng.sample(main, size)
        result = [n for n in main if n not in removed] + added
        if legal_deck(result):
            return dict(added=added, removed=removed, main=result)
        # Randomize priority within the next attempt.
    raise ValueError("No legal swap found")


def write_inventory():
    rows = inventory()
    with (HERE / "pool_inventory.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summary = dict(total=len(rows), baseline=sum(r["original_main"] for r in rows),
                   side=sum(r["original_side"] for r in rows),
                   foreign=sum(r["foreign"] for r in rows),
                   eligible_candidates=sum(r["eligible"] and not r["original_main"] for r in rows),
                   excluded=[dict(card=r["card"], reason=r["exclusion"]) for r in rows if not r["eligible"]])
    (HERE / "pool_inventory.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(write_inventory(), indent=2, ensure_ascii=False))
