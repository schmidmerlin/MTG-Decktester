"""Compare natural access associations in reference and stress runs."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def summarize(paths):
    counts = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    conditions = set()
    seen = set()
    total = wins = 0
    decks = set()
    code = set()
    for path in paths:
        with path.open(encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                game = json.loads(line)
                if game.get("outcome") not in ("win", "loss", "draw"):
                    continue
                meta = game.get("swap_log", {})
                if meta.get("schema") != 1:
                    raise ValueError("Missing swap metadata")
                conditions.add(meta["cohort"])
                decks.add(tuple(sorted(meta["deck_slots"])))
                code.add((meta["conditions"]["code_sha256"], meta["conditions"]["bracket"]))
                key = (tuple(sorted(meta["deck_slots"])), game["seed"])
                if key in seen:
                    raise ValueError("Duplicate game")
                seen.add(key)
                win = game["outcome"] == "win"
                total += 1
                wins += int(win)
                for card in set(meta["deck_slots"]):
                    rec = game["records"][card]
                    access = rec["access"]
                    drawn = bool(access and (access[1] in ("opening", "turn")
                                             or str(access[1]).startswith("engine:")))
                    row = counts[card]
                    offset = 0 if drawn else 2
                    row[offset] += 1
                    row[offset + 1] += int(win)
                    if drawn and rec["played"] is not None:
                        row[4] += 1
                        row[5] += int(win)
    if len(conditions) != 1:
        raise ValueError("Each scenario must contain exactly one cohort")
    return counts, next(iter(conditions)), decks, code, wins / total if total else 0


def contrast(reference, stress, minimum=40, base_wr=0.5):
    result = []
    for card in sorted(set(reference) & set(stress)):
        def stats(v):
            n, w, m, z, played, pw = v
            if not n or not m:
                return None
            a, b = w/n, z/m
            return dict(drawn_n=n, drawn_wins=w, absent_n=m, absent_wins=z,
                        drawn_wr=a, absent_wr=b, difference=a-b,
                        variance=a*(1-a)/n+b*(1-b)/m,
                        played_n=played, played_wins=pw)
        a, b = stats(reference[card]), stats(stress[card])
        if not a or not b:
            continue
        change = b["difference"] - a["difference"]
        # Conservative descriptive screen; shared seeds invalidate the
        # independence approximation, so no significance claim is made.
        se = math.sqrt(a["variance"] + b["variance"])
        enough = min(a["drawn_n"], a["absent_n"], b["drawn_n"], b["absent_n"]) >= minimum
        if enough and abs(change) > max(.05 * base_wr, 1.96*se):
            result.append(dict(card=card, reference=a, stress=b,
                               change_pp=100*change, relative_change=change/base_wr if base_wr else None, screening_se_pp=100*se))
    return sorted(result, key=lambda r: -abs(r["change_pp"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", nargs="+", required=True, type=Path)
    parser.add_argument("--stress", nargs="+", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--minimum", type=int, default=40)
    args = parser.parse_args()
    ref, rc, rd, rv, base_wr = summarize(args.reference)
    stress, sc, sd, sv, stress_wr = summarize(args.stress)
    if rd != sd or rv != sv:
        raise ValueError("Stress comparison requires the same deck set, code and bracket")
    if rc == sc:
        raise ValueError("Reference and stress must have distinct documented conditions")
    report = dict(reference_cohort=rc, stress_cohort=sc, base_wr=base_wr, stress_wr=stress_wr, minimum=args.minimum,
                  caveat="Descriptive screen; check scenario comparability and paired seeds",
                  cards=contrast(ref, stress, args.minimum, base_wr))
    with args.out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
