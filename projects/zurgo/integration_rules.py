"""Zurgo event resolution on the Python Lab table.

Events capture the source and relevant values before a simultaneous departure.
The opponent profiles remain abstract. No other simulator is invoked.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable
from .resolution import PriorityWindow, ZoneLedger, apnap_order


@dataclass
class Trigger:
    label: str
    resolve: Callable[[], None]
    controller: int = 0


class EventRules:
    def init_events(self):
        self.pending = []
        self.event_depth = 0
        self.resolving = False
        self.emblems = 0
        self.death_counts = {}
        self.life_gained_turn = False
        self.entered_tokens = []
        self.extra_combats = 0
        self.aurelia_used = set()
        self.exiled_links = {}
        self.delayed_exile = set()
        self.life_lock_until = None
        self.spell_stack = []
        self.zones = ZoneLedger()

    @contextmanager
    def stack_frame(self, label, controller, target=None):
        frame = dict(label=label, controller=controller, target=target)
        self.spell_stack.append(frame)
        self.note('stack_push', label=label, controller=controller,
                  target=getattr(target, 'uid', None))
        try:
            yield frame
        finally:
            if self.spell_stack.pop() is not frame:
                raise RuntimeError('Spell stack out of order')
            self.note('stack_pop', label=label)

    @contextmanager
    def event_batch(self):
        self.event_depth += 1
        try:
            yield
        finally:
            self.event_depth -= 1
            if not self.event_depth and not self.resolving:
                self.resolve_pending()

    def push(self, label, effect):
        self.pending.append(Trigger(label, effect))
        self.note('trigger_queued', ability=label)

    def resolve_pending(self):
        if self.resolving or self.event_depth:
            return
        self.resolving = True
        try:
            steps = 0
            while self.pending and self.winner is None:
                steps += 1
                if steps > 1000:
                    raise RuntimeError('Trigger loop exceeded diagnostic limit')
                PriorityWindow(self.live(), self.active).run(
                    lambda seat: None, self.pending)
                self.pending[:] = apnap_order(self.pending, self.active, lambda t: t.controller)
                trigger = self.pending.pop()
                self.note('trigger_resolved', ability=trigger.label)
                trigger.resolve()
                self.state_actions()
                self.check()
        finally:
            self.resolving = False

    def queue_ability(self, source, label, effect, *, attack=False, caused_by_self=True):
        count = self.trigger_count(source, attacking=attack)
        for _ in range(count):
            self.push(label, effect)
        # Firebender Ascension triggers on the attack-caused ability, not
        # on tokens entering already attacking.
        if attack and caused_by_self and source.kind == 'unit' and self.owner(source) == 0:
            for asc in self.permanents_named('Firebender Ascension'):
                for _ in range(count):
                    def ascend(asc=asc, label=label, effect=effect):
                        if self.owner(asc) != 0:
                            return
                        asc.quest = getattr(asc, 'quest', 0) + 1
                        if asc.quest >= 4:
                            self.push(label + ' (copy)', effect)
                    self.push('Firebender Ascension', ascend)

    def gain_life(self, amount, source=None):
        if amount > 0 and not self.life_locked():
            self.players[0].life += amount
            self.life_gained_turn = True

    def life_locked(self):
        return self.life_lock_until is not None

    def change_life(self, seat, amount):
        if seat == 0 and self.life_locked():
            return
        self.players[seat].life += amount
        if seat == 0 and amount > 0:
            self.life_gained_turn = True

    def token(self, *args, **kwargs):
        amount = kwargs.pop('amount', 1)
        with self.event_batch():
            create = super().token
            return [piece for _ in range(amount) for piece in create(*args, **kwargs)]

    def treasure(self):
        with self.event_batch():
            return super().treasure()

    def entered(self, entering):
        with self.event_batch():
            for source in list(self.players[0].board):
                if source.phased:
                    continue
                n = self.name(source)
                if source is not entering and entering.kind == 'unit':
                    if n == 'Purphoros, God of the Forge':
                        self.queue_ability(source, n, lambda s=source: self.hit_all(2, damage=True, source=s))
                    elif n == 'General Kreat, the Boltbringer':
                        self.queue_ability(source, n, lambda s=source: self.hit_all(1, damage=True, source=s))
                    elif n == "Warleader's Call":
                        self.queue_ability(source, n, lambda s=source: self.hit_all(1, damage=True, source=s))
                    elif n == 'Elas il-Kor, Sadistic Pilgrim':
                        self.queue_ability(source, n, lambda: self.gain_life(1))
                if n == 'Belladonna Took' and entering.token:
                    def bell(source=source):
                        count = self.belladonna_counts.get(source.uid, 0) + 1
                        self.belladonna_counts[source.uid] = count
                        if count == 1:
                            self.gain_life(1)
                        elif count == 2:
                            self.draw('Belladonna Took')
                        elif count == 3:
                            for unit in self.units(0):
                                unit.plus_counters = getattr(unit, 'plus_counters', 0) + 1
                            self.refresh_board()
                    self.queue_ability(source, n, bell)
            if entering.token:
                self.entered_tokens.append(entering)

    def remove(self, x, mode, cause, actor):
        return self.remove_many([(x, mode, cause, actor)])[0]

    def remove_many(self, events):
        # Snapshot all relevant sources before any permanent leaves.
        board = [x for x in self.players[0].board if not x.phased]
        sources = [(x, self.name(x), self.trigger_count(x)) for x in board]
        attacking = set(self.attacking)
        clamps = {g.attached_to for g in self.players[0].board
                  if self.name(g) == 'Skullclamp' and g.attached_to}
        results = []
        ajani_triggered = set()
        with self.event_batch():
            for x, mode, cause, actor in events:
                owner = self.owner(x)
                was_creature = x.kind == 'unit'
                # Skip the older diagnostic event handlers.
                # Bypass the fixture pilot's legacy Zurgo departure hook.
                from core import Table
                ok = Table.remove(self, x, mode, cause, actor)
                results.append(ok)
                if not ok:
                    continue
                if hasattr(self, '_piece_owners'):
                    self._piece_owners.pop(id(x), None)
                key = self.ids.get(x.uid)
                if key:
                    keep_exiled = x.commander and mode == 'exile' and cause == 'Mardu Siegebreaker' and owner == 0
                    destination = ('exile' if keep_exiled else 'command' if x.commander else 'exile' if mode == 'exile'
                                   else 'hand' if mode == 'bounce' else 'graveyard')
                    self.zones.move(key, destination)
                self.attacking.pop(x.uid, None)
                died = was_creature and mode in ('destroy', 'sacrifice', 'die', 'legend')
                if mode == 'sacrifice':
                    for source, name, count in sources:
                        if name == 'Mayhem Devil':
                            for _ in range(count):
                                self.push(name, lambda s=source: self.ping(s))
                if owner == 0 and was_creature and x.token and mode != 'phase':
                    for source, name, count in sources:
                        if name == 'Zurgo Stormrender':
                            for _ in range(count):
                                if x.uid in attacking:
                                    self.push(name, lambda: self.draw('Zurgo Stormrender'))
                                else:
                                    self.push(name, lambda: self.hit_all(1))
                if died:
                    for source, name, count in sources:
                        if name == 'Elas il-Kor, Sadistic Pilgrim' and owner == 0 and source is not x:
                            for _ in range(count):
                                self.push(name, lambda: self.hit_all(1))
                        if name == 'Pitiless Plunderer' and owner == 0 and source is not x:
                            for _ in range(count):
                                self.push(name, self.treasure)
                        if (name == 'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel'
                                and source is not x and not getattr(source, 'face', 0)):
                            for _ in range(count):
                                self.push(name, lambda s=source: self.sephiroth_death(s))
                        if name == 'Ajani, Nacatl Pariah // Ajani, Nacatl Avenger' and (
                            owner == 0 and source is not x and 'Cat' in getattr(x, 'subtypes', ())
                            and not getattr(source, 'face', 0)):
                            if source.uid not in ajani_triggered:
                                ajani_triggered.add(source.uid)
                                for _ in range(count):
                                    self.push('Ajani transforms', lambda s=source: self.ajani_transform(s))
                    if x.uid in clamps:
                        self.push('Skullclamp', lambda: (self.draw('Skullclamp'), self.draw('Skullclamp')))
                    for _ in range(self.emblems):
                        self.push('Sephiroth emblem', self.drain_one)
                if owner == 0 and x.uid in self.exiled_links:
                    linked = self.exiled_links.pop(x.uid)
                    ref = self.exile_link_refs.pop(x.uid, None)
                    # 'Until' returns the card immediately, without a trigger.
                    if ref and self.zones.valid(ref, 'exile'):
                        self.return_card(linked)
                if died and getattr(x, 'rebirth', False):
                    key = self.ids.get(x.uid)
                    if key:
                        self.push('Malakir Rebirth', lambda k=key: self.return_card(k, tapped=True))
            self.refresh_board()
        return results

    def drain_one(self):
        opponents = [i for i in self.live() if i != 0]
        if opponents:
            target = min(opponents, key=lambda i: self.players[i].life)
            self.change_life(target, -1)
            self.gain_life(1)

    def sephiroth_death(self, source):
        self.drain_one()
        count = self.death_counts.get(source.uid, 0) + 1
        self.death_counts[source.uid] = count
        if count == 4 and self.owner(source) == 0 and not getattr(source, 'face', 0):
            self.transform(source)
            self.emblems += 1

