"""Bounded B4 tutor screening to a natural T4-access target.

Only an explicit configuration may choose cuts and tutors. No games run
without --execute. Each candidate uses the same ordered cut/seed schedule.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import random
import signal
import traceback

from . import run_gc_explore as gc
from .gc_black_rules import BlackTutorPilot, imperial_data
from .tutor_review_rules import INTENT, TUTORS, intent_data
from .run_land_shortlist import BASE
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import summarize, is_land, DIRECT_TUTORS
from .land_metrics import include_fetches
from .sideboard_preflight import load_pool
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = set(TUTORS) | {'Imperial Seal'}
VALID = {'win', 'loss', 'draw'}
TARGET, CAP, SEED = 50, 700, 8640000000


def init():
    gc.init()
    gc.engine.DATA[INTENT] = intent_data()
    gc.engine.DATA['Imperial Seal'] = imperial_data()
    DIRECT_TUTORS.add(INTENT)
    signal.signal(signal.SIGALRM, gc.engine.alarm)


def build(config):
    deck = json.loads(BASE.read_text())['maindeck']
    data = gc.engine.DATA
    names, cuts = config['tutors'], config['cuts']
    if not names or len(set(names)) != len(names) or not set(names) <= ALLOWED:
        raise ValueError('Invalid tutor list')
    if not cuts or len(set(cuts)) != len(cuts):
        raise ValueError('Provide distinct approved cuts')
    if any(n not in deck or is_land(n, data) for n in cuts):
        raise ValueError('Every cut must be a nonland in the reference deck')
    if set(names) & set(deck) or len(deck) != 99:
        raise ValueError('Invalid reference deck or tutor already present')
    rng = random.Random(SEED)
    order = []
    while len(order) < CAP:
        block = cuts.copy()
        rng.shuffle(block)
        order.extend(block)
    return deck, order[:CAP]


def play(name, i, cut, deck):
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        d = deck.copy()
        d[d.index(cut)] = name
        engine = gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        pod = [engine.b4.plan(SEED+i, j)['kind'] for j in range(3)]
        class Bounded(BlackTutorPilot):
            def add(self, *args, **kwargs):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('board limit')
                return super().add(*args, **kwargs)
        t = Bounded(['pilot', *pod], SEED+i, cfg)
        t.setup()
        t.starting_seat = i % 4
        t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *d])
        result = engine.run_table(t, 'B4', i % 4, cfg.limit, fixture='zurgo-tutor-t4')
        events = result['events']
        searches = [e['card'].rsplit('#', 1)[0] for e in events
                    if e['event'] == 'search' and e.get('source') == name]
        # Keep the actual selected instance through to its subsequent play.
        chosen, accessed, played = {}, set(), set()
        for e in events:
            card = e.get('card')
            if not isinstance(card, str):
                continue
            if e['event'] == 'search' and e.get('source') == name:
                chosen[card] = card.rsplit('#', 1)[0]
                # Hand tutors receive the card before emitting the search log.
                if name not in ('Vampiric Tutor', 'Enlightened Tutor', 'Imperial Seal'):
                    accessed.add(card)
            if card in chosen and e['event'] == 'access':
                accessed.add(card)
            if card in chosen and e['event'] in ('cast', 'land', 'tutor_to_board'):
                played.add(card)
                if e['event'] == 'tutor_to_board':
                    accessed.add(card)
        row = include_fetches(summarize(result), events, i % 4)
        return dict(index=i, seed=SEED+i, seat=i % 4, cut=cut, searches=searches,
                    target_access=[chosen[c] for c in accessed],
                    target_played=[chosen[c] for c in played], **row)
    except TimeoutError as exc:
        return dict(index=i, seed=SEED+i, cut=cut, outcome='technical_limit', reason=str(exc))
    except Exception:
        return dict(index=i, seed=SEED+i, cut=cut, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def execute_arm(name, deck, cuts, folder):
    count = valid = 0
    outcomes = Counter()
    with gzip.open(folder / (name.replace(' ', '_')+'.jsonl.gz'), 'xt', encoding='utf8') as f:
        for i, cut in enumerate(cuts):
            row = play(name, i, cut, deck)
            f.write(json.dumps(row, ensure_ascii=False)+'\n')
            outcomes[row['outcome']] += 1
            if row['outcome'] == 'error':
                f.flush()
                raise RuntimeError(row['reason'])
            if row['outcome'] in VALID:
                valid += 1
                count += name in row.get('t4', [])
            if count >= TARGET:
                break
    return dict(card=name, attempts=sum(outcomes.values()), valid=valid,
                t4_n=count, target_met=count >= TARGET, outcomes=dict(outcomes))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    init()
    deck, cuts = build(config)
    pre = check_pool(ROOT, config['tutors'], ['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    cap = len(config['tutors'])*CAP
    if cap > 5000:
        raise SystemExit('Aggregate budget exceeds 5,000')
    manifest = dict(bracket='B4', pilot='BlackTutorPilot', seed=SEED,
                    target_t4=TARGET, attempts_per_card_cap=CAP, max_games=cap,
                    tutors=config['tutors'], cuts=config['cuts'], cut_schedule=cuts,
                    deck_sha256=sha(deck), sources=sources(),
                    t4_definition='Natural opening/draw or successful fetch by own turn 4; other tutor access separate.')
    if not a.execute:
        print(json.dumps({k:manifest[k] for k in ('tutors','cuts','target_t4','max_games')},indent=2))
        print('Preflight passed; no games started.')
        return
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    folder = a.out/'games'
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=a.workers, initializer=init) as pool:
        futures = [pool.submit(execute_arm,n,deck,cuts,folder) for n in config['tutors']]
        results = []
        for f in as_completed(futures):
            row = f.result()
            results.append(row)
            print(row,flush=True)
    (a.out/'complete.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    if not all(r['target_met'] for r in results):
        raise SystemExit('T4 coverage target not reached; inspect results before extending.')


if __name__ == '__main__':
    main()
