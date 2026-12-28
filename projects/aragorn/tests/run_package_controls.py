"""Paired B4 package controls. Synthetic creatures are diagnostic, not legal cards."""
import argparse
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import gzip
import hashlib
import json
import random
import re
import signal
import traceback

# Install the validated expanded pilot, including Reconnaissance.
import run_accepted_exploratory
import run_current
import bridge
import common
import sim
from run_thalia_tax_diagnostic import TaxTable
from run_current import PLANS

ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = tuple(run_current.zones['Maindeck'])
CHEAP = ("Avacyn's Pilgrim", "Birds of Paradise", "Delighted Halfling",
         "Elvish Mystic", "Fyndhorn Elves", "Llanowar Elves", "Noble Hierarch")
SCALE = ("Bloom Tender", "Heronblade Elite", "Selvala, Heart of the Wilds")
GRANT = ("Inga and Esika", "Enduring Vitality")
ALARM = "Intruder Alarm"
# Each tuple describes creatures replaced with vanilla, and named spell swaps.
CONFIGS = {
    'R0': ((), {}),
    'R1': (CHEAP + SCALE, {}),
    'A1': ((), {ALARM: None}),
    'A2': ((), {ALARM: 'Reconnaissance'}),
    'B1': (SCALE + GRANT, {}),
    'B2': (GRANT, {}),
    'B3': (CHEAP + SCALE + GRANT, {ALARM: None}),
    'C1': (CHEAP + SCALE, {ALARM: None}),
    'D1': ((), {'Arcane Denial': 'Reconnaissance'}),
}
TAX = {'E0': (False, False), 'Eself': (True, False), 'Eenemy': (False, True)}
# E both-on is R0. Kinnan is retained in all arms because it amplifies mana.
assert all(n in ORIGINAL for n in CHEAP + SCALE + GRANT + (ALARM, 'Arcane Denial'))
assert len(set(CHEAP + SCALE + GRANT)) == 12
assert 'Reconnaissance' not in ORIGINAL

# Register distinct diagnostic cards. Preserve original cost, colour and type
# line, replacing rules text and using MV/MV as the generic body.
for name in CHEAP + SCALE + GRANT:
    meta = common.front(name)
    assert sim.iscre(name)
    label = 'Vanilla control — ' + name
    mv = common.mv(name)
    assert int(mv) == mv and mv > 0
    common.cards[label] = dict(name=label, mana_cost=common.cost(name),
        cmc=mv, type_line=common.typ(name), colors=list(meta.get('colors', [])),
        color_identity=list(common.colors(name)), power=str(int(mv)),
        toughness=str(int(mv)), oracle_text='')
    bridge.PIPS[label] = re.findall(r'\{([^}]+)\}', common.cost(name))

def deck_for(key):
    if key in TAX:
        return ORIGINAL
    vanilla, swaps = CONFIGS[key]
    result = []
    for n in ORIGINAL:
        if n in vanilla:
            result.append('Vanilla control — ' + n)
        elif n in swaps:
            if swaps[n] is not None:
                result.append(swaps[n])
        else:
            result.append(n)
    assert len(result) in (98, 99) and len(result) == len(set(result))
    assert sum(sim.landopt(n) for n in result) == sum(sim.landopt(n) for n in ORIGINAL)
    return tuple(result)

def timeout(signum, frame):
    raise TimeoutError('15 second game budget')

def play(args):
    key, index = args
    seed = 29100000 + 8 * (index // 4) + index % 4
    pod = random.Random(30000000 + index).choices(list(PLANS),
                  weights=[v[0] for v in PLANS.values()], k=3)
    deck = deck_for(key)
    bridge.MAIN_DECK = deck
    bridge.Hero.scenario_deck = deck
    # Deck is shuffled by the pilot. Seed matching alone does not guarantee
    # identical positions after deletions and differing random consumption.
    own, enemy = TAX.get(key, (True, True))
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(15)
    try:
        t = TaxTable(seed, pod, own, enemy)
        t.stop_on_pilot_loss = True
        t.roundtrip()
        outcome = 'win' if t.winner == 0 else 'loss' if t.winner not in (None, -1) else 'draw' if t.winner == -1 else 'limit'
        return dict(test=key,index=index,seed=seed,pod=pod,outcome=outcome,
                    round=t.round,route=t.reason,thalia_events=dict(t.tax_stats))
    except TimeoutError:
        return dict(test=key,index=index,seed=seed,outcome='limit',route='timeout')
    except Exception as exc:
        if 'BoardBudgetExceeded' in str(exc):
            return dict(test=key,index=index,seed=seed,outcome='limit',route='technical_board_budget')
        return dict(test=key,index=index,seed=seed,outcome='error',error=traceback.format_exc())
    finally:
        signal.alarm(0)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--games',type=int,default=600)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    if a.games < 1 or not 1 <= a.workers <= 8: p.error('invalid settings')
    keys=[*CONFIGS,*TAX]
    manifest=dict(status='planned',games_per_test=a.games,bracket='B4',
        configurations={k:list(deck_for(k)) for k in keys},
        tax_modes=TAX, both_on='R0',
        seed_schedule='29100000 + 8*(index//4) + index%4',
        pod_schedule='weighted PLANS, random.Random(30000000 + index)',
        note='Vanilla controls are synthetic MV/MV creatures with original type and cost.',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print('Tests:',keys,flush=True)
    if not a.execute: return
    a.out.mkdir(parents=True,exist_ok=False)
    path=a.out/'run.json'
    def save(): path.write_text(json.dumps(manifest,indent=2)+'\n')
    manifest['status']='running';save()
    counts={k:Counter() for k in keys}
    try:
        with gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8',compresslevel=5) as f, Pool(a.workers) as pool:
            for key in keys:
                for row in pool.imap(play,((key,i) for i in range(a.games)),chunksize=2):
                    f.write(json.dumps(row,separators=(',',':'))+'\n')
                    counts[key][row['outcome']]+=1
                    if row['outcome']=='error': raise RuntimeError(row['error'])
                f.flush()
                print(key,dict(counts[key]),flush=True)
                manifest['counts']={k:dict(v) for k,v in counts.items()};save()
        manifest['status']='finished'
    except BaseException:
        manifest['status']='interrupted';raise
    finally: save()

if __name__=='__main__': main()
