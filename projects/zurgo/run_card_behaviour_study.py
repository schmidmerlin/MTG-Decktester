"""Targeted B4 behaviour study on a frozen Zurgo deck-list JSON."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import signal
import traceback

from .analysis_logging import AnalysisPilot
from .sideboard_rules import SideboardB4
from .playable_adapter import b4, run_table
from .review_adapter import submitted
from .sideboard_preflight import check_selected_pool, load_pool

CARDS = ['Pitiless Plunderer', 'Isshin, Two Heavens as One', 'Deflecting Swat',
         'Untimely Malfunction', 'Yawgmoth, Thran Physician',
         'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel',
         'Mardu Siegebreaker']
ALIASES = {n: n for n in CARDS}
ALIASES.update({'Sephiroth': CARDS[5], 'Sephiroth enters': CARDS[5],
                'Sephiroth, One-Winged Angel': CARDS[5],
                'Yawgmoth': CARDS[4], 'Mardu Siegebreaker enters': CARDS[6]})


class StudyPilot(AnalysisPilot, SideboardB4):
    def targeted(self, i, x, mode='exile'):
        held = [k for k in self.hand if self.cards[k]['name'] in CARDS[2:4]]
        start = len(self.analysis_log.rows)
        if i != 0 and held and self.owner(x) == 0:
            self.analysis_record('study_target_window', held=held, target=self.name(x),
                mode=mode, context=self.analysis_snapshot())
        result = super().targeted(i, x, mode)
        recent = self.analysis_log.rows[start:]
        redirects = [r for r in recent if r['event'] == 'redirect']
        casts = [r['data'].get('card') for r in recent if r['event'] == 'cast'
                 and card_name(r['data'].get('card')) in CARDS[2:4]]
        if redirects and casts:
            self.analysis_record('study_redirect_result', card=casts[-1],
                                 redirects=len(redirects))
        return result

    def treasure(self):
        last = self.analysis_log.rows[-1] if self.analysis_log.rows else {}
        source = (last.get('data', {}).get('ability')
                  if last.get('event') == 'trigger_resolved' else None)
        result = super().treasure()
        if source == 'Pitiless Plunderer':
            self.analysis_record('study_plunderer_treasure', count=len(result))
        return result

    def trigger_count(self, source, attacking=False):
        count = super().trigger_count(source, attacking=attacking)
        if attacking and count > 1 and self.has_card(CARDS[1]):
            self.analysis_record('study_isshin_multiplier', source=self.name(source), count=count)
        return count

    def intercept(self, i, why, targets):
        held = [k for k in self.hand if self.cards[k]['name'] in CARDS[2:4]]
        if i != 0 and held:
            self.analysis_record('study_intercept_window', held=held, reason=why,
                targets=[self.name(u) for u in targets], context=self.analysis_snapshot())
        return super().intercept(i, why, targets)

    def link_creature(self, source):
        choices = [u for u in self.units(0) if u is not source and not u.token
                   and u.uid in self.ids and 'shroud' not in u.traits]
        if self.name(source) == 'Mardu Siegebreaker':
            self.analysis_record('study_mardu_link_options',
                choices=[self.name(u) for u in choices], context=self.analysis_snapshot())
        result = super().link_creature(source)
        if self.name(source) == 'Mardu Siegebreaker':
            linked = self.exiled_links.get(source.uid)
            self.analysis_record('study_mardu_link_result',
                card=linked, zone=self.zones.locations.get(linked))
        return result

    def copy_token(self, original, **kwargs):
        linked = any(original is x for x in self.exile_snapshots.values())
        result = super().copy_token(original, **kwargs)
        if linked:
            self.analysis_record('study_mardu_copy', original=self.name(original),
                attacking=kwargs.get('attacking'), count=len(result),
                surviving=sum(self.owner(x) == 0 for x in result))
        return result

    def transform(self, source):
        name = self.name(source)
        result = super().transform(source)
        if name == CARDS[5]:
            self.analysis_record('study_seph_transform', card=name)
        return result

    def proliferate(self, selected):
        selected = list(selected)
        result = super().proliferate(selected)
        self.analysis_record('study_proliferate', targets=[self.name(x) for x in selected])
        return result

    def sacrifice_for_cost(self, victim, reason):
        self.analysis_record('study_sacrifice_cost', reason=reason, victim=self.name(victim),
            context=self.analysis_snapshot())
        return super().sacrifice_for_cost(victim, reason)


def card_name(key):
    return key.rsplit('#', 1)[0] if isinstance(key, str) else None


def analyse(events, outcome):
    """Per-game counts. Windows are observations, not proven legal responses."""
    stats = {n: Counter() for n in CARDS}
    details = []
    for e in events:
        kind, d = e['event'], e['data']
        key = card_name(d.get('card'))
        name = key if key in stats else ALIASES.get(d.get('ability'))
        if kind == 'access' and name:
            stats[name]['access_games'] = 1
        if kind == 'cast' and name:
            stats[name]['cast_games'] = 1
            stats[name]['casts'] += 1
        if kind == 'resolution' and name:
            stats[name]['resolved' if d.get('success') else 'countered'] += 1
        if kind == 'trigger_resolved' and name:
            stats[name]['triggers'] += 1
            stats[name]['trigger_games'] = 1
        if kind == 'analysis_main_choice':
            ctx = d['context']
            available = {card_name(o['card']) for o in d['options']}
            selected = card_name((d.get('selected') or {}).get('card'))
            for n in CARDS:
                if any(card_name(k) == n for k in ctx['hand']):
                    stats[n]['hand_decisions'] += 1
                    if n in available:
                        stats[n]['offered_decisions'] += 1
                        if selected != n:
                            stats[n]['passed_over'] += 1
        if kind in ('study_target_window', 'study_intercept_window'):
            for n in {card_name(k) for k in d['held']} & set(CARDS):
                stats[n]['observed_windows'] += 1
                stats[n]['window_games'] = 1
        if kind == 'study_sacrifice_cost':
            n = ALIASES.get(d['reason'])
            if n:
                stats[n]['sacrifice_costs'] += 1
                stats[n]['sacrifice_games'] = 1
        if kind == 'access' and d.get('source') in ('Yawgmoth', 'Sephiroth'):
            n = ALIASES[d['source']]
            stats[n]['draw_effect_cards'] += 1
        if kind == 'study_mardu_link_result':
            stats[CARDS[6]]['linked'] += int(bool(d.get('card')))
            stats[CARDS[6]]['linked_outside_exile'] += int(bool(d.get('card')) and d.get('zone') != 'exile')
        if kind == 'study_mardu_copy':
            stats[CARDS[6]]['copies'] += d['count']
            stats[CARDS[6]]['surviving_copies'] += d['surviving']
            stats[CARDS[6]]['copy_games'] = 1
        if kind == 'study_seph_transform':
            stats[CARDS[5]]['transforms'] += 1
        if kind == 'study_proliferate':
            stats[CARDS[4]]['proliferate_observed'] += 1
        if kind == 'analysis_treasure_created':
            stats[CARDS[0]]['all_treasures_in_triggered_trace'] += d['count']
        if kind == 'study_redirect_result':
            n = card_name(d.get('card'))
            if n in stats:
                stats[n]['redirects'] += d['redirects']
        if kind == 'study_plunderer_treasure':
            stats[CARDS[0]]['attributed_treasures'] += d['count']
        if kind == 'study_isshin_multiplier':
            stats[CARDS[1]]['multiplier_evaluations'] += 1
        if ((kind in ('cast', 'resolution', 'access') and key in stats) or
            (kind == 'trigger_resolved' and name) or kind.startswith('study_') or
            kind in ('redirect', 'analysis_sacrifice_choice')):
            if kind == 'analysis_sacrifice_choice' or kind in ('cast','resolution','access') or name or kind.startswith('study_') or kind == 'redirect':
                # Compact evidence, without copying every board snapshot.
                compact = {k:v for k,v in d.items() if k != 'context'}
                if 'context' in d:
                    ctx = d['context']
                    compact['context'] = dict(hand=ctx['hand'], mana=ctx['mana'],
                        life=ctx['life'], board=ctx['board'])
                details.append(dict(seq=e['seq'], round=e['round'], phase=e['phase'],
                                    event=kind, data=compact))
    for n in CARDS:
        if stats[n]['cast_games']:
            stats[n]['cast_wins'] = int(outcome == 'win')
        if stats[n]['access_games']:
            stats[n]['access_wins'] = int(outcome == 'win')
    return stats, details


def timeout(*_):
    raise TimeoutError('15 second watchdog')


def worker(args):
    seed, seat, deck = args
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(15)
    try:
        data, zones = submitted()
        _, _, _, extra = load_pool()
        data.update(extra)
        cfg = b4.High.default_config()
        cfg.limit = 30
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
        t = StudyPilot(['pilot', *pod], seed, cfg, analysis_cards=CARDS)
        t.setup()
        t.prepare_sideboard(data, zones['Commander'] + deck)
        result = run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-behaviour-study')
        outcome = result['outcome']
        if outcome not in ('win','loss','draw'):
            return dict(seed=seed, seat=seat, outcome=outcome, reason=result.get('reason'))
        stats, details = analyse(t.analysis_log.rows, outcome)
        # Full trace is optional output for reproducibility and further inspection.
        return dict(seed=seed, seat=seat, outcome=outcome, round=result['round'],
            stats=stats, details=details, trace=t.analysis_log.export())
    except TimeoutError as e:
        return dict(seed=seed, seat=seat, outcome='technical_limit', reason=str(e))
    except Exception:
        return dict(seed=seed, seat=seat, outcome='error', error=traceback.format_exc())
    finally:
        signal.alarm(0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deck-list', required=True, type=Path)
    p.add_argument('--seed-start', type=int, default=5100000000)
    p.add_argument('--games', type=int, default=300)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    if a.games < 1 or a.workers < 1:
        p.error('games and workers must be positive')
    preflight = check_selected_pool()
    if not preflight['ready']:
        raise RuntimeError(preflight)
    config = json.loads(a.deck_list.read_text())
    deck = config['maindeck']
    if len(deck) != 99 or not set(CARDS) <= set(deck):
        raise ValueError('Expected 99 cards containing all study cards')
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket='B4', deck=config, cards=CARDS, attempts=a.games,
        seed_start=a.seed_start, seats='index modulo 4', workers=a.workers, timeout=15,
        deck_file_sha256=hashlib.sha256(a.deck_list.read_bytes()).hexdigest(),
        code_sha256={str(q):hashlib.sha256(q.read_bytes()).hexdigest()
                     for q in sorted(Path('projects/zurgo').glob('*.py'))},
        interpretation='Behaviour diagnostics; no pilot or deck changes')
    (a.out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    totals = {n:Counter() for n in CARDS}
    outcomes = Counter()
    examples = {n:[] for n in CARDS}
    tasks = [(a.seed_start+i, i%4, deck) for i in range(a.games)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool, \
         (a.out/'games.jsonl').open('x') as games, \
         gzip.open(a.out/'traces.jsonl.gz', 'xt', encoding='utf8') as traces:
        for i, r in enumerate(pool.map(worker, tasks), 1):
            trace = r.pop('trace', None)
            if trace is not None:
                traces.write(json.dumps(dict(seed=r['seed'], **trace), ensure_ascii=False)+'\n')
            details = r.pop('details', [])
            outcomes[r['outcome']] += 1
            for n, s in r.get('stats', {}).items():
                totals[n].update(s)
                if len(examples[n]) < 2 and (s.get('cast_games') or s.get('window_games')):
                    matching = [d for d in details if n in json.dumps(d, ensure_ascii=False)
                                or any(alias in json.dumps(d, ensure_ascii=False)
                                       for alias, target in ALIASES.items() if target == n)]
                    examples[n].append(dict(seed=r['seed'], outcome=r['outcome'], events=matching[:12]))
            games.write(json.dumps(r, ensure_ascii=False)+'\n')
            if i % 50 == 0:
                games.flush()
                print(i, '/', a.games, flush=True)
    summary = dict(outcomes=outcomes, cards=totals,
        note='Window counts are observed hooks, not verified legal responses. Treasure and redirect totals are not attributed to a specific card.')
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (a.out/'examples.json').write_text(json.dumps(examples, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(outcomes), flush=True)
    if outcomes['error']:
        raise RuntimeError('Study contains errors; inspect games.jsonl')


if __name__ == '__main__':
    main()
