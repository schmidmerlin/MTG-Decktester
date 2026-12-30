"""Inspect a compact Analysis Logging run without loading the whole trace."""
import argparse
from collections import Counter
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--seed', type=int, help='Print the chronological trace for this seed')
    parser.add_argument('--round', type=int, help='Limit the trace to a round')
    parser.add_argument('--event', action='append', help='Filter trace event types; repeatable')
    args = parser.parse_args()
    outcomes, events, triggers = Counter(), Counter(), Counter()
    found = False
    with (args.run / 'games.jsonl').open(encoding='utf8') as f:
        for line in f:
            game = json.loads(line)
            analysis = game['analysis']
            outcomes[game['outcome']] += 1
            triggers['triggered' if analysis['triggered'] else 'untriggered'] += 1
            events.update(e['event'] for e in analysis['events'])
            if args.seed == game['seed']:
                found = True
                print(json.dumps({k: game.get(k) for k in ('seed', 'outcome', 'round')}, ensure_ascii=False))
                print('trigger:', json.dumps(analysis['trigger'], ensure_ascii=False))
                for e in analysis['events']:
                    if args.round is not None and e['round'] != args.round:
                        continue
                    if args.event and e['event'] not in args.event:
                        continue
                    print(json.dumps(e, ensure_ascii=False))
    if args.seed is not None:
        if not found:
            parser.error('Seed not found')
    else:
        print(json.dumps(dict(outcomes=outcomes, coverage=triggers,
                              logged_events=events), indent=2))


if __name__ == '__main__':
    main()
