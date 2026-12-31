"""Current Gandalf throughput testpool, with temporary Round 2 exclusions."""
import argparse
import csv
import json
from fractions import Fraction
from .audit import HERE

SOURCE = HERE / "results/throughput-b3-round2-c4-safe-n500"
ACTIVE = HERE / "throughput_pool_active.json"


def qualify():
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    with (SOURCE / "cards.csv").open(newline="") as f:
        rows = {r["card"]: r for r in csv.DictReader(f)}
    candidates = manifest["candidates"]
    def rate(n):
        r = rows[n]
        return Fraction(int(r["drawn_wins"]), int(r["drawn_n"]))
    average = sum(map(rate, candidates), Fraction()) / len(candidates)
    cutoff = average - Fraction(1, 100)
    def record(n):
        r = rows[n]
        return dict(card=n, drawn_n=int(r["drawn_n"]), drawn_wr=100*float(rate(n)),
                    difference_pp=100*float(rate(n)-average))
    # The preceding comparison covered the ten cards returned to the pool.
    returned = {r["card"] for r in json.loads((SOURCE/"reference.json").read_text())["removed"]}
    excluded = sorted((n for n in candidates if n in returned and rate(n) < cutoff), key=lambda n:(rate(n), n))
    kept = sorted((n for n in candidates if n not in excluded), key=lambda n:(-rate(n), n))
    return dict(source="throughput-b3-round2-c4-safe-n500",
        reference="throughput_round2_reference.json",
        criterion="Drawn WR strictly more than 1 percentage point below unweighted candidate mean, among the ten returned cards",
        candidate_mean_pct=100*float(average), cutoff_pct=100*float(cutoff),
        active=[record(n) for n in kept], temporarily_excluded=[record(n) for n in excluded],
        active_deck_unchanged=True)


def active_pool():
    return [r["card"] for r in json.loads(ACTIVE.read_text())["active"]]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    result = qualify()
    if a.write:
        ACTIVE.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
    print(len(result["active"]), "active,", len(result["temporarily_excluded"]), "temporarily excluded")
