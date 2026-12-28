"""Descriptive checks on existing retest logs. No games are simulated."""
import argparse
import gzip
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects/aragorn/tests"))
from run_aurelia_retained import adapter

SOURCE = ROOT / "archive/aragorn/results/2026-12-28-b4-aurelia-retained-01"
CMD = "Aragorn, the Uniter"
PAIRS = [(n, "Intruder Alarm") for n in ("Bloom Tender", "Heronblade Elite", "Kinnan, Bonder Prodigy",
          "Inga and Esika", "Selvala, Heart of the Wilds", "Enduring Vitality")]
PAIRS += [(n, CMD) for n in ("Aragorn and Arwen, Wed", "Éowyn, Shieldmaiden", "Faramir, Steward of Gondor",
                             "Bloom Tender", "Lavinia, Azorius Renegade")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    sel = {v["id"]:v for v in json.loads((SOURCE / "selection.json").read_text())}
    main = set(adapter.base.engine.original_main) | {CMD}
    meta = adapter.base.gc.metadata.cards
    counts = defaultdict(Counter)
    turns = defaultdict(list)
    co = {a+" + "+b:defaultdict(Counter) for a,b in PAIRS}
    bloom = Counter()
    def colors(n):
        m = meta.get(n, {})
        return set(m.get("card_faces", [m])[0].get("colors", []))
    def permanent(n):
        t = meta.get(n, {}).get("type_line", "").split(" — ")[0]
        return any(x in t for x in ("Creature", "Artifact", "Enchantment", "Planeswalker", "Battle")) and "Land" not in t
    with gzip.open(SOURCE / "games.jsonl.gz", "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            if r["outcome"] not in ("win", "loss", "draw"):
                continue
            v = sel[r["variant"]]
            deck = main - set(v["removed"]) | set(v["added"])
            cards = {n:(access, played) for n,access,played in r["cards"]}
            win = int(r["outcome"] == "win")
            for n in ("Aragorn and Arwen, Wed", "Bloom Tender", "Lavinia, Azorius Renegade"):
                if n not in deck:
                    continue
                c = counts[n]
                c["deck_games"] += 1
                c["deck_wins"] += win
                access, played = cards.get(n, (None, None))
                if access:
                    c["access_"+str(access.get("origin"))] += 1
                if played is not None:
                    c["played"] += 1
                    c["played_wins"] += win
                    turns[n].append(played)
                if n == "Bloom Tender" and played is not None:
                    bloom["played"] += 1
                    earlier = [m for m,(_,t) in cards.items() if m != n and t is not None and
                               t < played and permanent(m) and colors(m) - {"G"}]
                    same = [m for m,(_,t) in cards.items() if m != n and t == played and
                            permanent(m) and colors(m) - {"G"}]
                    bloom["earlier_other_color_permanent_played"] += bool(earlier)
                    bloom["same_turn_other_color_permanent_played"] += bool(same)
            for a,b in PAIRS:
                if not {a,b} <= deck:
                    continue
                ap = cards.get(a,(None,None))[1] is not None
                bp = cards.get(b,(None,None))[1] is not None
                key = ("A" if ap else "-") + ("B" if bp else "-")
                co[a+" + "+b][key]["n"] += 1
                co[a+" + "+b][key]["wins"] += win
    out = dict(source=str(SOURCE.relative_to(ROOT)), caveats=[
        "Descriptive associations across different four-swap decks. Playing both is not evidence of simultaneous presence or causal synergy.",
        "Bloom proxy uses earlier recorded plays of nonland permanents with a nongreen color; it cannot establish they remained on board or mana actually produced.",
        "Access origins record first access. Life gained, ability activations and removal events are not in these compact logs."],
        card_counts=counts, mean_play_turn={n:statistics.mean(t) if t else None for n,t in turns.items()},
        bloom_proxy=bloom, co_play=co)
    args.out.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    main()
