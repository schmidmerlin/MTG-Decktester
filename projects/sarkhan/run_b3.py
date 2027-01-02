"""B3 entry point. Statistical runs require full game-path validation."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from .preflight import check


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=300)
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--allow-extended", action="store_true",
                        help="Explicitly authorized sample above the standard N300")
    parser.add_argument("--seed", type=int, default=970000)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    limit = 1000 if args.allow_extended else 300
    if not 1 <= args.games <= limit:
        parser.error(f"Use 1–{limit} games")
    readiness = check()
    if readiness["cards"] != 100:
        parser.exit(2, f"Deck has {readiness['cards']} cards including commander; expected 100.\n")
    if args.diagnostic and args.games > 12:
        parser.error("Diagnostics are limited to 12 games")
    if not args.diagnostic and not readiness["ready"]:
        parser.exit(2, "B3 blocked: full-deck validation is incomplete.\n")
    if not args.diagnostic:
        # Evidence must still pass on the current checkout before a statistical run.
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                        "projects/sarkhan/tests", "-q"], check=True)
    # This module must implement game(seed, seat) on the real Lab path.
    from .pilot import game
    from .testboard_pilot import TestboardPilot
    from collections import Counter
    outcomes = Counter()
    with args.out.open("x") as output:
        for index in range(args.games):
            result = game(args.seed + index, index % 4, pilot_class=TestboardPilot)
            outcomes[result["outcome"]] += 1
            output.write(json.dumps(result, ensure_ascii=False) + "\n")
    print(json.dumps(dict(outcomes)))


if __name__ == "__main__":
    main()
