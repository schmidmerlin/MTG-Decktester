"""Deterministic resolution primitives for the Zurgo Lab adapter."""
from dataclasses import dataclass


@dataclass
class PriorityAction:
    label: str
    execute: object
    legal: object


class PriorityWindow:
    """Passes reset on an action. Seats are ordered from the active player."""
    def __init__(self, live, active, limit=1000):
        self.order = sorted(live, key=lambda i: (i - active) % 4)
        self.limit = limit

    def run(self, choose, stack):
        passes = index = steps = 0
        while self.order and passes < len(self.order):
            steps += 1
            if steps > self.limit:
                raise RuntimeError('Priority window exceeded limit')
            seat = self.order[index]
            action = choose(seat)
            if action is None:
                passes += 1
                index = (index + 1) % len(self.order)
            else:
                if not action.legal():
                    raise ValueError('Illegal priority action: ' + action.label)
                action.execute(stack)
                passes = 0
                index = (index + 1) % len(self.order)


def apnap_order(triggers, active, controller):
    """Return bottom-to-top order, preserving each controller's chosen order."""
    return sorted(triggers, key=lambda t: (controller(t) - active) % 4)


class ZoneLedger:
    """Track object incarnations; a reference expires when the card changes zone."""
    ZONES = frozenset(('library', 'hand', 'battlefield', 'graveyard', 'exile', 'command', 'stack'))

    def __init__(self):
        self.locations = {}
        self.generations = {}

    def move(self, card, zone):
        if zone not in self.ZONES:
            raise ValueError(zone)
        old = self.locations.get(card)
        if old != zone:
            self.generations[card] = self.generations.get(card, 0) + 1
            self.locations[card] = zone
        return card, self.generations[card]

    def valid(self, ref, zone=None):
        card, generation = ref
        return self.generations.get(card) == generation and (
            zone is None or self.locations.get(card) == zone)
