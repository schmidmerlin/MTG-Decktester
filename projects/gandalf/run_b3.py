"""Run the Gandalf pilot with the unchanged B3 opponent profiles."""
import argparse
import json
from pathlib import Path
from collections import Counter
from .audit import HERE
from .playable import GandalfPilot
from .diagnostic import b3
import schedule


def deck():
    import sys
    root = HERE.parents[1]
    sys.path.insert(0, str(root / "tools"))
    from deck_project import read_deck
    return read_deck(HERE / "deck.txt")


def game(seed, seat=0, pilot_class=GandalfPilot):
    cfg = b3.calibrated()
    profiles = schedule.pod_for_game(seed, 0, "balanced")[1:]
    t = pilot_class(["pilot", *profiles], seed=seed, config=cfg)
    t.load_deck(deck()["Maindeck"])
    order = [(j-seat) % 4 for j in range(4)]
    for rnd in range(1, cfg.limit+1):
        t.round = rnd
        for i in order:
            if i not in t.live():
                continue
            t.phase = "main"
            if i == 0:
                t.own_turn()
                while 0 in t.extra_turns and t.winner is None:
                    t.extra_turns.remove(0)
                    t.own_turn()
            else:
                t.start(i)
                t.develop(i)
                t.check()
                if t.winner is None:
                    t.combat(i)
                if t.postcombat and t.winner is None and i in t.live():
                    t.phase = "post"
                    t.develop(i)
            t.check()
            t.finish()
            if t.winner is not None:
                break
        if t.winner is not None:
            break
    outcome = {None: "limit", -1: "draw", 0: "win"}.get(t.winner, "loss")
    result = dict(seed=seed, seat=seat, outcome=outcome, round=t.round,
                  winner=t.winner, reason=t.reason, events=t.log)
    if hasattr(t, "decisions"):
        result["decisions"] = t.decisions
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=12)
    parser.add_argument("--seed", type=int, default=910000)
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--pilot", choices=("baseline", "strategic"), default="strategic")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.diagnostic:
        if not 1 <= args.games <= 12:
            parser.error("Diagnostic runs are limited to 1–12 games")
    else:
        from .preflight import run
        result = run()
        if not result["ready"]:
            parser.error("Full pool preflight is blocked")
        if not 1 <= args.games <= 300:
            parser.error("Use 1–300 games")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    from .strategy import StrategicPilot
    pilot_class = StrategicPilot if args.pilot == "strategic" else GandalfPilot
    counts = Counter()
    with args.out.open("x") as f:
        for i in range(args.games):
            try:
                result = game(args.seed+i, i % 4, pilot_class)
            except Exception as e:
                result = dict(seed=args.seed+i, seat=i % 4, outcome="error", error=repr(e))
                f.write(json.dumps(result) + "\n")
                raise
            counts[result["outcome"]] += 1
            f.write(json.dumps(result) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    main()
