"""B3 exploratory nonland swaps with per-card presence coverage."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import signal
import traceback

from .sideboard_preflight import load_pool, check_selected_pool
from .run_sideboard import game, BoardComplexityLimit

TARGET = 500
BLOCK = 40
SWAPS = 6
BOARD_LIMIT = 300
TIME_LIMIT = 15
SEED = 3100000000
DIRECT_TUTORS = {'Demonic Tutor', 'Gamble', 'Ranger-Captain of Eos'}


def is_land(name, data):
    return ('Land' in data[name]['type_line'].split(' // ')[0]
            or name in ('Fell the Profane', 'Malakir Rebirth',
                        'Fell the Profane // Fell Mire', 'Malakir Rebirth // Malakir Mire'))


def pick(items, weights, rng, n):
    """Sequential weighted sampling without replacement; save conditional probabilities."""
    pool = list(items)
    selected, probabilities = [], []
    for _ in range(n):
        w = [weights[x] for x in pool]
        total = sum(w)
        point = rng.random() * total
        index = len(pool) - 1
        for i, value in enumerate(w):
            point -= value
            if point < 0:
                index = i
                break
        selected.append(pool.pop(index))
        probabilities.append(w[index] / total)
    return selected, probabilities


def select(main, board, coverage, variant_id):
    rng = random.Random(SEED + variant_id)
    outgoing = [n for n in main]  # distinct nonland slots
    def weight(n, state):
        deficit = max(0, TARGET - coverage[n][state])
        return max(0.01, deficit / TARGET)
    out, po = pick(outgoing, {n: weight(n, 'out') for n in outgoing}, rng, SWAPS)
    inc, pi = pick(board, {n: weight(n, 'in') for n in board}, rng, SWAPS)
    deck = [inc[out.index(n)] if n in out else n for n in main]
    digest = hashlib.sha256(json.dumps(deck, ensure_ascii=False).encode()).hexdigest()
    return dict(id=variant_id, selection_seed=SEED + variant_id, out=out, **{'in': inc},
                conditional_probabilities={'out': po, 'in': pi}, maindeck=deck, sha256=digest)


def summarize(result):
    events = result.pop('events')
    seat = result['seat']
    natural, drawn, played, early, tutored = set(), set(), set(), set(), set()
    top_tutors = {'Enlightened Tutor', 'Vampiric Tutor', 'Mystical Tutor',
                  'Worldly Tutor', 'Imperial Seal'}
    searches = {(e.get('source'), e.get('card')) for e in events
                if e.get('event') == 'search' and isinstance(e.get('card'), str)}
    top, tutor_access, tutor_board_access = {}, [], []
    pending_fetch = None

    def early_access(e):
        rnd = e.get('round', 999)
        return e.get('source') == 'opening' or rnd < 4 or (
            rnd == 4 and (e.get('active', 0) + seat) % 4 <= seat)

    for e in events:
        kind = e['event']
        card = e.get('card')
        if not isinstance(card, str):
            continue
        name = card.rsplit('#', 1)[0]
        source = e.get('source')
        if kind == 'search' and source in top_tutors:
            top[card] = source
        if kind == 'fetch':
            pending_fetch = (name, e.get('target'))
        if kind == 'access':
            direct = source in DIRECT_TUTORS or (source, card) in searches
            if card in top or direct:
                tutor = top.pop(card, source)
                tutored.add(name)
                tutor_access.append(dict(card=name, source=tutor, round=e.get('round'),
                                         mode='topdeck' if tutor in top_tutors else 'direct'))
            elif source != 'bounce' and not (source == 'Zurgo Stormrender' and name == 'Zurgo Stormrender'):
                natural.add(name)
                drawn.add(name)
                if early_access(e):
                    early.add(name)
        if kind in ('cast', 'land'):
            played.add(name)
        if kind == 'tutor_to_board':
            # Only a resolved library-to-battlefield move emits this event.
            played.add(name)
            tutor_board_access.append(dict(card=name, source=source, round=e.get('round')))
        if kind == 'land' and e.get('fetched'):
            # A fetched land counts as Drawn and Played in Zurgo reports.
            drawn.add(name)
            if early_access(e):
                early.add(name)
            if pending_fetch and pending_fetch[1] == card:
                played.add(pending_fetch[0])
            pending_fetch = None
    return dict(metric_schema='tutor-draw-separate-board-played-v2', outcome=result['outcome'], reason=result.get('reason'), round=result.get('round'),
                drawn=sorted(drawn), drawn_natural=sorted(natural), played=sorted(played),
                t4=sorted(early), tutored=sorted(tutored), tutor_access=tutor_access, tutor_board_access=tutor_board_access)


def alarm_handler(signum, frame):
    raise TimeoutError('game exceeded time budget')


def run_block(variant):
    rows = []
    previous = signal.signal(signal.SIGALRM, alarm_handler)
    for i in range(BLOCK):
        seed = SEED + 1000000 + variant['id'] * BLOCK + i
        try:
            signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
            result = summarize(game('B3', seed, i % 4, variant, board_limit=BOARD_LIMIT))
        except (BoardComplexityLimit, TimeoutError) as exc:
            result = {'outcome': 'technical_limit', 'reason': str(exc)}
        except Exception:
            result = {'outcome': 'error', 'error': traceback.format_exc()[-4000:]}
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        rows.append(dict(variant=variant['id'], seed=seed, seat=i % 4, **result))
    signal.signal(signal.SIGALRM, previous)
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--max-variants', type=int, default=400)
    args = p.parse_args()
    check = check_selected_pool()
    if not check['ready']:
        raise SystemExit('Preflight failed: ' + json.dumps(check))
    zones, board, _, extra = load_pool()
    from .review_adapter import submitted
    data, _ = submitted()
    data.update(extra)
    mainlist = zones['Maindeck']
    eligible = [n for n in mainlist if not is_land(n, data)]
    assert len(eligible) == len(set(eligible)) and len(board) == 50
    pool = list(dict.fromkeys(mainlist + board + zones['Commander']))
    treatment = set(eligible + board)
    coverage = {n: Counter() for n in treatment}
    stats = {n: {k: Counter() for k in ('in', 'out', 'drawn', 'played', 't4', 'tutored')}
             for n in pool}
    outcomes, variants = Counter(), []
    args.out.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[2]
    paths = [str(p.relative_to(root)) for p in (root / 'projects/zurgo').glob('*.py')]
    paths += ['projects/zurgo/deck.txt', 'projects/zurgo/cards.json',
              'projects/zurgo/sideboard_cards.json', 'projects/zurgo/pilot_validation.json',
              'baseline_v06/Lab/core.py', 'baseline_v06/Lab/b3.py',
              'baseline_v06/Lab/b4.py', 'baseline_v06/Lab/pilot.py']
    manifest = dict(metric_schema='tutor-draw-separate-board-played-v2', bracket='B3', target_per_presence_state=TARGET, block=BLOCK, swaps=SWAPS,
                    board_limit=BOARD_LIMIT, game_timeout_seconds=TIME_LIMIT,
                    selection='weighted without replacement by remaining presence deficit; 0.01 floor',
                    seed_base=SEED, seats='index modulo 4', max_variants=args.max_variants,
                    preflight=check, land_classification='front land plus Fell and Malakir MDFCs',
                    sources={p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in sorted(set(paths))},
                    limitations=['Abstract opponents lack identified searches and coloured spells.'])
    (args.out/'run.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    with ProcessPoolExecutor(max_workers=args.workers) as executor, \
         (args.out/'games.jsonl').open('x', encoding='utf8') as log, \
         (args.out/'variants.jsonl').open('x', encoding='utf8') as selections:
        for start in range(0, args.max_variants, 4):
            batch = [select(eligible, board, coverage, i)
                     for i in range(start, min(start+4, args.max_variants))]
            # Put the selected substitutions into the original 99-card list.
            for v in batch:
                replacement = dict(zip(v['out'], v['in']))
                v['maindeck'] = [replacement.get(n, n) for n in mainlist]
                v['sha256'] = hashlib.sha256(json.dumps(v['maindeck'], ensure_ascii=False).encode()).hexdigest()
            for v, rows in zip(batch, executor.map(run_block, batch)):
                variants.append(v)
                selections.write(json.dumps(v, ensure_ascii=False)+'\n')
                present = set(v['maindeck']) | set(zones['Commander'])
                for row in rows:
                    log.write(json.dumps(row, ensure_ascii=False)+'\n')
                    outcome = row['outcome']
                    outcomes[outcome] += 1
                    if outcome not in ('win', 'loss', 'draw'):
                        continue
                    win = int(outcome == 'win')
                    for n in pool:
                        state = 'in' if n in present else 'out'
                        stats[n][state]['n'] += 1
                        stats[n][state]['wins'] += win
                        if n in coverage:
                            coverage[n][state] += 1
                    for metric in ('drawn', 'played', 't4', 'tutored'):
                        for n in row[metric]:
                            if n in stats:
                                stats[n][metric]['n'] += 1
                                stats[n][metric]['wins'] += win
                log.flush()
                selections.flush()
            minimum = min(min(coverage[n]['in'], coverage[n]['out']) for n in treatment)
            print(f'variants={len(variants)} games={sum(outcomes.values())} min_presence={minimum}', flush=True)
            if outcomes['error']:
                break
            if minimum >= TARGET:
                break
    summary = dict(metric_schema='tutor-draw-separate-board-played-v2', outcomes=dict(outcomes), variants=len(variants),
                   target_reached=all(min(coverage[n]['in'], coverage[n]['out']) >= TARGET for n in treatment),
                   stats={n: {k: dict(v) for k, v in metrics.items()} for n, metrics in stats.items()},
                   eligible=sorted(treatment), main=mainlist, board=board)
    (args.out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
