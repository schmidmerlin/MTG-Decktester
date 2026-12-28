"""Summarise first-cast battlefield context from package-context game records."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path


def analyse(records):
    totals, present, ages = Counter(), Counter(), Counter()
    seen_games = set()
    for r in records:
        if r.get("schema") != 1:
            raise ValueError("Unsupported package schema")
        key = (r["bracket"], r["game_id"])
        if key in seen_games:
            raise ValueError("Duplicate game")
        seen_games.add(key)
        if r["outcome"] not in ("win", "loss", "draw"):
            continue
        bracket, win = r["bracket"], int(r["outcome"] == "win")
        first = set()
        for event in r["events"]:
            if event["event"] != "spell_cast":
                continue
            card = event["card"]
            if card in first:
                continue
            first.add(card)
            k = (bracket, card)
            totals[k, "n"] += 1
            totals[k, "w"] += win
            # Count a named permanent at most once per first cast, even for tokens.
            board = {}
            for p in event["board"]:
                if p.get("token") or p["name"] == card:
                    continue
                board.setdefault(p["name"], p)
            for name, permanent in board.items():
                pair = (bracket, card, name)
                present[pair, "n"] += 1
                present[pair, "w"] += win
                age = permanent.get("age_turns")
                bucket = "unknown" if age is None else "same turn" if age == 0 else "earlier turn"
                ages[pair, bucket, "n"] += 1
                ages[pair, bucket, "w"] += win
    rows = []
    for bracket, card, permanent in sorted({k for k, _ in present}):
        key = (bracket, card, permanent)
        n, w = present[key, "n"], present[key, "w"]
        total, wins = totals[(bracket, card), "n"], totals[(bracket, card), "w"]
        absent, absent_w = total-n, wins-w
        rows.append(dict(bracket=bracket, card=card, permanent=permanent,
                         present_n=n, present_wins=w, present_wr=w/n,
                         absent_n=absent, absent_wins=absent_w,
                         absent_wr=absent_w/absent if absent else None,
                         same_turn=ages[key, "same turn", "n"],
                         same_turn_wr=(ages[key, "same turn", "w"]/ages[key, "same turn", "n"]
                                       if ages[key, "same turn", "n"] else None),
                         earlier_turn=ages[key, "earlier turn", "n"],
                         earlier_turn_wr=(ages[key, "earlier turn", "w"]/ages[key, "earlier turn", "n"]
                                          if ages[key, "earlier turn", "n"] else None),
                         unknown=ages[key, "unknown", "n"]))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="JSONL or JSONL.GZ of per-game records")
    parser.add_argument("output", type=Path, help="New CSV file")
    args = parser.parse_args()
    opener = gzip.open if args.input.suffix == ".gz" else open
    with opener(args.input, "rt", encoding="utf8") as stream:
        rows = analyse(json.loads(line) for line in stream if line.strip())
    fields = ["bracket", "card", "permanent", "present_n", "present_wins", "present_wr",
              "absent_n", "absent_wins", "absent_wr", "same_turn", "same_turn_wr",
              "earlier_turn", "earlier_turn_wr", "unknown"]
    with args.output.open("x", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
