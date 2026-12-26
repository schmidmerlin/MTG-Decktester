"""Compare paired B3/B4 batches and summarize recorded diagnostic events."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

CARDS = ("Command Tower", "City of Brass", "Mana Confluence", "Sea of Clouds",
         "Forest", "Gaea's Cradle", "Esper Sentinel", "Adeline, Resplendent Cathar",
         "Paladin Danse, Steel Maverick", "Arcane Denial", "Lavinia, Azorius Renegade",
         "Eladamri's Call", "Flare of Fortitude", "Path to Exile")
EVENTS = {
    "opponent_wipe": ("opponent_wipe",),
    "pilot_targeted_removal_losses": ("pilot_loss_removal_",),
    "pilot_wipe_losses": ("pilot_loss_enemy_wipe_", "pilot_loss_wipe_minus"),
    "opponent_combo_attempts": ("opponent_combo_attempt",),
    "pilot_combo_answers": ("pilot_combo_answer",),
    "sentinel_extra_draws": ("sentinel_extra_draw",),
    "opponent_remove_mana_events": ("opponent_mana_remove",),
    "opponent_counter_mana_events": ("opponent_mana_counter",),
}


def read(path):
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def accessed(game, card, metric):
    rec = game["records"][card]
    access = rec["access"]
    natural = bool(access and (access[1] in ("opening", "turn") or
                               str(access[1]).startswith("engine:")))
    if metric == "drawn":
        return natural
    if metric == "played":
        return rec["played"] is not None
    return bool(natural and access[0] <= 4)


def paired_effect(a, b, card, metric, repeats=2000):
    # Resample matched seeds. Estimate the difference of raw effects, in pp.
    aa, bb = ({g["seed"]: g for g in group} for group in (a, b))
    if aa.keys() != bb.keys():
        raise ValueError("Unmatched seeds")
    cells = Counter((aa[s]["outcome"] == "win", accessed(aa[s], card, metric),
                     bb[s]["outcome"] == "win", accessed(bb[s], card, metric))
                    for s in aa if aa[s]["outcome"] in ("win", "loss", "draw")
                    and bb[s]["outcome"] in ("win", "loss", "draw"))
    def estimate(counts):
        n = sum(counts.values())
        a_win = sum(v * k[0] for k, v in counts.items())
        b_win = sum(v * k[2] for k, v in counts.items())
        an = sum(v * k[1] for k, v in counts.items())
        bn = sum(v * k[3] for k, v in counts.items())
        if not an or not bn:
            return None
        aw = sum(v * k[0] * k[1] for k, v in counts.items())
        bw = sum(v * k[2] * k[3] for k, v in counts.items())
        return 100 * ((aw/an - a_win/n) - (bw/bn - b_win/n))
    point = estimate(cells)
    rng = random.Random(42017)
    keys, weights = list(cells), list(cells.values())
    samples = []
    for _ in range(repeats):
        v = estimate(Counter(rng.choices(keys, weights=weights, k=sum(weights))))
        if v is not None:
            samples.append(v)
    samples.sort()
    return dict(delta_pp=point, ci_low=samples[int(.025*len(samples))] if samples else None,
                ci_high=samples[min(len(samples)-1, int(.975*len(samples)))] if samples else None)


def main():
    p = argparse.ArgumentParser()
    for name in ("b3", "b4", "diag3", "diag4", "out"):
        p.add_argument("--"+name, required=True, type=Path)
    args = p.parse_args()
    a, b = read(args.b3), read(args.b4)
    result = {"paired_effects": {}, "events": {},
              "note": "Exploratory paired seed bootstrap, 2000 replicates, no multiplicity correction. "
                      "Event labels may differ between models and are not complete action logs."}
    for card in CARDS:
        result["paired_effects"][card] = {m: paired_effect(a, b, card, m)
                                            for m in ("drawn", "played", "t4")}
    for bracket, path in (("B3", args.diag3), ("B4", args.diag4)):
        games = read(path)
        summary = {}
        for label, prefixes in EVENTS.items():
            summary[label] = {}
            for phase in ("early", "later"):
                values = [sum(n for k, n in (g["events"] or {}).items()
                              if k.startswith(phase+":") and
                              k.split(":", 1)[1].startswith(prefixes)) for g in games]
                summary[label][phase] = dict(events=sum(values), games=sum(x > 0 for x in values))
        result["events"][bracket] = dict(n=len(games), counts=summary)
    with args.out.open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
