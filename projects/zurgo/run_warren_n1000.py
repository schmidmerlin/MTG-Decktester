"""Observational B4 N1000 replay with Warren Soultrader entry logging."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import traceback

from . import run_current_main_n500 as base
from .analysis_logging import plain
from .tutor_review_rules import TutorPilot

WARREN = 'Warren Soultrader'
ZURGO = 'Zurgo Stormrender'
SEED = base.SEED
TARGET = 1000


class WarrenTrace(TutorPilot):
    """Observe choices without changing pilot decisions or random state."""
    def __init__(self, *args, **kwargs):
        self.trace = []
        self.entry_seen = False
        super().__init__(*args, **kwargs)

    def snapshot(self):
        return dict(life=self.players[0].life, mana=self.players[0].mana,
                    zurgo=self.has_card(ZURGO),
                    life_locked=self.life_locked(),
                    hand=[self.cards[k]['name'] for k in self.hand],
                    board=[dict(uid=x.uid, name=self.name(x) or x.kind,
                                token=x.token, attacking=x.uid in self.attacking,
                                delayed=bool(getattr(x, 'delayed', False)),
                                tapped=x.tapped)
                           for x in self.players[0].board if not x.phased])

    def record(self, event, **data):
        self.trace.append(dict(event=event, round=self.round, phase=getattr(self, 'phase', ''),
                               **plain(data)))

    def entered(self, entering):
        if self.name(entering) == WARREN:
            self.entry_seen = True
            self.record('warren_entered', context=self.snapshot())
        return super().entered(entering)

    def note(self, event, **kw):
        card = kw.get('card')
        is_warren = isinstance(card, str) and card.rsplit('#', 1)[0] == WARREN
        if is_warren and event in ('access', 'cast', 'resolution'):
            self.record('warren_' + event, payload=kw)
        elif self.entry_seen and event in ('cast', 'resolution', 'mana', 'attack', 'blocks',
                 'trigger_queued', 'trigger_resolved', 'loss', 'zurgo_draw_denial',
                 'additional_combat', 'opponent_spell', 'answer'):
            self.record(event, payload=kw)
        return super().note(event, **kw)

    def observe_main_choice(self, options, selected):
        held = any(self.cards[k]['name'] == WARREN for k in self.hand)
        if held or self.entry_seen:
            def describe(o):
                return dict(score=o[0], card=self.cards[o[1]]['name'], face=o[2], x=o[3])
            self.record('main_choice', selected=describe(selected) if selected else None,
                        options=[describe(o) for o in options], context=self.snapshot())

    def sacrifice(self, outlet, victim, color='B'):
        if self.entry_seen or self.name(outlet) == WARREN:
            self.record('sacrifice_choice', outlet=self.name(outlet), victim=self.name(victim),
                        victim_id=victim.uid, token=victim.token,
                        attacking=victim.uid in self.attacking,
                        delayed=bool(getattr(victim, 'delayed', False)),
                        context=self.snapshot())
        result = super().sacrifice(outlet, victim, color=color)
        if self.entry_seen or self.name(outlet) == WARREN:
            self.record('sacrifice_result', outlet=self.name(outlet), success=bool(result))
        return result

    def remove_many(self, events):
        events = list(events)
        if self.entry_seen:
            for x, mode, cause, actor in events:
                if self.owner(x) == 0 and x.token:
                    self.record('token_departure', uid=x.uid, name=self.name(x) or x.kind,
                                creature=x.kind == 'unit', attacking=x.uid in self.attacking,
                                delayed=bool(getattr(x, 'delayed', False)), mode=mode, cause=cause,
                                zurgo=self.has_card(ZURGO))
        return super().remove_many(events)

    def draw(self, source):
        if self.entry_seen:
            self.record('draw', source=source)
        return super().draw(source)

    def treasure(self):
        result = super().treasure()
        if self.entry_seen:
            self.record('treasure_created', count=len(result))
        return result

    def end_combat(self):
        if self.entry_seen and self.has_card(WARREN) and self.has_card(ZURGO):
            eligible = [x for x in self.units(0) if x.token and getattr(x, 'delayed', False)
                        and x.uid in self.attacking]
            self.record('end_combat_window', eligible=[x.uid for x in eligible],
                        context=self.snapshot())
        return super().end_combat()


def attempt(i):
    seed = SEED + i
    seat = i % 4
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        engine = base.gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        pod = [engine.b4.plan(seed, j)['kind'] for j in range(3)]
        deck = json.loads(base.BASE.read_text())['maindeck']

        class Bounded(WarrenTrace):
            def add(self, *a, **kw):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a, **kw)

        table = Bounded(['pilot', *pod], seed, cfg)
        table.setup()
        table.starting_seat = seat
        table.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
        result = engine.run_table(table, 'B4', seat, cfg.limit, fixture='zurgo-b4-current-main-n500')
        events = result['events']
        summary = base.include_fetches(base.summarize(result), events, seat)
        return dict(index=i, seed=seed, seat=seat, entry_seen=table.entry_seen,
                    trace=table.trace, **summary)
    except TimeoutError as exc:
        return dict(index=i, seed=seed, seat=seat, outcome='technical_limit', reason=str(exc))
    except Exception:
        return dict(index=i, seed=seed, seat=seat, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--execute', action='store_true')
    args = p.parse_args()
    cfg = json.loads(base.BASE.read_text())
    assert len(cfg['maindeck']) == 99 and base.sha(cfg['maindeck']) == cfg['deck_sha256']
    if not args.execute:
        print('Planned 1000 valid games, B4, unchanged current_main; entry-triggered observation.')
        return
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket='B4', target=TARGET, seed=SEED, max_attempts=1100,
                    deck_sha256=cfg['deck_sha256'], deck=cfg['maindeck'], commander=cfg['commander'],
                    pilot='TutorPilot with observational mixin', turn_limit=30,
                    seconds_per_game=15, board_limit=300, sources=base.sources(),
                    logging='Entry, cast timing, choices, token departures, sacrifices, draws, mana and combat windows; no future library order.')
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    counts = Counter()
    i = 0
    with ProcessPoolExecutor(max_workers=args.workers, initializer=base.init) as pool, \
            gzip.open(args.out / 'games.jsonl.gz', 'xt', encoding='utf8') as out:
        while sum(counts[k] for k in base.VALID) < TARGET:
            size = min(24, TARGET - sum(counts[k] for k in base.VALID), 1100 - i)
            if size <= 0:
                raise RuntimeError('Attempt budget exhausted')
            for row in pool.map(attempt, range(i, i + size), chunksize=1):
                out.write(json.dumps(row, ensure_ascii=False) + '\n')
                counts[row['outcome']] += 1
                if row['outcome'] == 'error':
                    raise RuntimeError(row['reason'])
            i += size
            out.flush()
    (args.out / 'complete.json').write_text(json.dumps(dict(attempts=i, outcomes=counts,
                                                            valid=TARGET), indent=2) + '\n')
    print(dict(counts))


if __name__ == '__main__':
    main()
