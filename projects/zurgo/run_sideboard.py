"""Run a bounded sideboard diagnostic only after full Zurgo pool preflight."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from .sideboard_preflight import check_selected_pool, load_pool
from .sideboard_swaps import make_variant


class BoardComplexityLimit(Exception):
    """A diagnostic run exceeded its declared board size budget."""


def game(bracket, seed, seat, variant, board_limit=None):
    # Import after preflight in the public runner.
    from .sideboard_rules import SideboardB3, SideboardB4
    from .playable_adapter import b3, b4, run_table
    zones, _, _, extra = load_pool()
    from .review_adapter import submitted
    data, _ = submitted()
    data.update(extra)
    if bracket == 'B3':
        cfg = b3.calibrated()
        pod = b3.sample_profiles(seed, cfg)[1:]
        cls = SideboardB3
    elif bracket == 'B4':
        cfg = b4.High.default_config()
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
        cls = SideboardB4
    else:
        raise ValueError(bracket)
    cfg.limit = 30
    if board_limit is not None:
        class BoundedTable(cls):
            def add(self, *args, **kwargs):
                if sum(len(p.board) for p in self.players) >= board_limit:
                    raise BoardComplexityLimit(f'board reached {board_limit} permanents')
                return super().add(*args, **kwargs)
        cls = BoundedTable
    table = cls(['pilot', *pod], seed, cfg)
    if bracket == 'B4':
        table.setup()
    table.prepare_sideboard(data, [zones['Commander'][0], *variant['maindeck']])
    return run_table(table, bracket, seat, cfg.limit, fixture='zurgo-sideboard-diagnostic')


def run(destination):
    check = check_selected_pool()
    if not check['ready']:
        raise RuntimeError('Full Zurgo pool preflight failed: ' + json.dumps(check, ensure_ascii=False))
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    variants = [make_variant(2026122900 + v, swaps=6) for v in range(8)]
    (destination / 'selection.json').write_text(json.dumps(variants, ensure_ascii=False, indent=2) + '\n')
    root = Path(__file__).resolve().parents[2]
    sources = [
        'projects/zurgo/sideboard_rules.py', 'projects/zurgo/opponent_objects.py',
        'projects/zurgo/run_sideboard.py', 'projects/zurgo/sideboard_swaps.py',
        'projects/zurgo/full_adapter.py',
        'projects/zurgo/integration_rules.py', 'projects/zurgo/integration_combat.py',
        'projects/zurgo/pilot_validation.json', 'projects/zurgo/deck.txt',
        'projects/zurgo/sideboard_cards.json', 'baseline_v06/Lab/core.py',
        'baseline_v06/Lab/b3.py', 'baseline_v06/Lab/b4.py',
    ]
    fingerprints = {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in sources}
    _, _, _, data = load_pool()
    main_data, _ = __import__('projects.zurgo.review_adapter', fromlist=['submitted']).submitted()
    land_counts = {v['sha256']: sum(
        'Land' in (data.get(n) or main_data[n])['type_line'].split(' // ')[0]
        for n in v['maindeck']) for v in variants}
    summary = {'source_sha256': fingerprints, 'starting_land_counts': land_counts,
               'purpose': 'bounded diagnostic only', 'swaps': 6, 'variants': 8,
               'games_per_variant_per_bracket': 8, 'seed_start': 23000,
               'seat': 'game index modulo 4', 'limit': 30,
               'pilot': 'SideboardB3/SideboardB4', 'opponents': 'existing Python Lab B3/B4',
               'preflight': check, 'brackets': {}}
    with (destination / 'games.jsonl').open('x', encoding='utf8') as out:
        for bracket in ('B3', 'B4'):
            outcomes = Counter()
            usage = {n: Counter() for v in variants for n in v['in']}
            for v in variants:
                for i in range(8):
                    seed = 23000 + i
                    result = game(bracket, seed, i % 4, v)
                    outcomes[result['outcome']] += 1
                    for e in result['events']:
                        n = e.get('card', '').rsplit('#', 1)[0] if isinstance(e.get('card'), str) else ''
                        if n in usage and e['event'] in ('access', 'cast', 'land'):
                            usage[n][e['event']] += 1
                        ability = e.get('ability')
                        if ability in usage:
                            usage[ability]['trigger'] += 1
                    # Preserve all events to inspect decisions and unresolved limitations.
                    out.write(json.dumps({'bracket': bracket, 'variant': v['sha256'],
                        'seed': seed, 'result': result}, ensure_ascii=False) + '\n')
            summary['brackets'][bracket] = {'outcomes': dict(outcomes),
                'candidate_event_counts': {k: dict(v) for k, v in usage.items()}}
    summary['selection_sha256'] = hashlib.sha256((destination / 'selection.json').read_bytes()).hexdigest()
    (destination / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.out), ensure_ascii=False, indent=2))
    except RuntimeError as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
