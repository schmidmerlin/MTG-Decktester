"""Run the optional Zurgo analysis logger on ordinary seeded games."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from .analysis_logging import AnalysisPilot
from .sideboard_rules import SideboardB3, SideboardB4
from .playable_adapter import b3, b4, run_table
from .review_adapter import submitted
from .sideboard_preflight import check_selected_pool, load_pool


class AnalysisB3(AnalysisPilot, SideboardB3):
    pass


class AnalysisB4(AnalysisPilot, SideboardB4):
    pass


def play(bracket, seed, seat, cards, trigger_event=None):
    data, zones = submitted()
    _, _, _, extra = load_pool()
    data.update(extra)
    names = zones['Commander'] + zones['Maindeck']
    missing = set(cards) - set(names)
    if missing:
        raise ValueError('Selected cards are not in the submitted deck: ' + ', '.join(sorted(missing)))
    if bracket == 'B3':
        cfg = b3.calibrated()
        pod = b3.sample_profiles(seed, cfg)[1:]
        cls = AnalysisB3
    elif bracket == 'B4':
        cfg = b4.High.default_config()
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
        cls = AnalysisB4
    else:
        raise ValueError(bracket)
    cfg.limit = 30
    table = cls(['pilot', *pod], seed, cfg, analysis_cards=cards, trigger_event=trigger_event)
    if bracket == 'B4':
        table.setup()
    table.prepare_sideboard(data, names)
    result = run_table(table, bracket, seat, cfg.limit, fixture='zurgo-analysis')
    result.pop('events', None)
    log = table.analysis_log.export()
    # Preserve every game in the denominator, even when no trigger occurs.
    if not log['triggered']:
        log['events'] = []
    return dict(result, seed=seed, seat=seat, analysis=log)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bracket', choices=('B3', 'B4'), required=True)
    parser.add_argument('--card', action='append', required=True, help='Exact card name; repeat for multiple cards')
    parser.add_argument('--trigger-event', help='Also enable full detail on this event name')
    parser.add_argument('--seed-start', type=int, default=540000)
    parser.add_argument('--games', type=int, default=4)
    parser.add_argument('--out', required=True, type=Path, help='New output directory')
    args = parser.parse_args()
    if args.games < 1:
        parser.error('--games must be positive')
    preflight = check_selected_pool()
    if not preflight['ready']:
        raise RuntimeError('Pool preflight failed: ' + json.dumps(preflight))
    _, zones = submitted()
    missing = set(args.card) - set(zones['Commander'] + zones['Maindeck'])
    if missing:
        parser.error('Cards not in submitted deck: ' + ', '.join(sorted(missing)))
    args.out.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[2]
    paths = list((root / 'projects/zurgo').glob('*.py'))
    paths += [root / p for p in ('projects/zurgo/deck.txt', 'projects/zurgo/cards.json',
        'projects/zurgo/sideboard_cards.json', 'projects/zurgo/pilot_validation.json',
        'baseline_v06/Lab/core.py', 'baseline_v06/Lab/pilot.py',
        'baseline_v06/Lab/b3.py', 'baseline_v06/Lab/b4.py',
        'baseline_v06/Lab/profile_answers.py')]
    hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(set(paths))}
    manifest = dict(bracket=args.bracket, cards=args.card, trigger_event=args.trigger_event,
        seed_start=args.seed_start, games=args.games, seat='index modulo 4',
        deck=zones['Commander'] + zones['Maindeck'], source_sha256=hashes,
        purpose='diagnostic only; not an independent card-effect estimate')
    (args.out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    outcomes, triggered = Counter(), 0
    with (args.out / 'games.jsonl').open('x', encoding='utf8') as out:
        for i in range(args.games):
            row = play(args.bracket, args.seed_start + i, i % 4, args.card, args.trigger_event)
            outcomes[row['outcome']] += 1
            triggered += int(row['analysis']['triggered'])
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    summary = dict(outcomes=dict(outcomes), triggered_games=triggered,
                   untriggered_games=args.games-triggered)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
