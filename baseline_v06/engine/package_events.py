"""Compact cast-boundary event collection. No full board snapshots are stored."""
from contextlib import contextmanager
from functools import wraps


class PackageEvents:
    def __init__(self):
        self.events = []
        self.active = {}
        self.spells = 0
        self.error = None

    def event(self, kind, **fields):
        self.events.append(dict(kind=kind, **fields))

    def cast(self, game, name):
        # Reconcile immediately before cast triggers. Only differences are saved.
        # This is the observed state at the cast boundary, after costs.
        current = {p["id"]: p for p in game.board if not p.get("token")}
        if len(current) != sum(not bool(p.get("token")) for p in game.board):
            self.error = "duplicate permanent ID"
            raise ValueError(self.error)
        for ident in self.active.keys() - current.keys():
            self.event("left", id=ident, observed_turn=game.turn)
        for ident in current.keys() - self.active.keys():
            p = current[ident]
            self.event("entered", id=ident, card=p["n"], entered_turn=p.get("turn"),
                       observed_turn=game.turn)
        self.active = {i: p["n"] for i, p in current.items()}
        self.spells += 1
        creatures = [p for p in game.board if p.get("cre") and not p.get("land")]
        power = sum(game.effective_power(p) for p in creatures)
        self.event("cast", card=name, turn=game.turn, number=self.spells,
                   creatures=len(creatures), power=power,
                   lands=sum(bool(p.get("land")) for p in game.board))


@contextmanager
def observe_casts(hero_class, recorder):
    owned = "cast_triggers" in hero_class.__dict__
    original = hero_class.cast_triggers

    @wraps(original)
    def wrapped(game, name, *args, **kwargs):
        recorder.cast(game, name)
        return original(game, name, *args, **kwargs)

    hero_class.cast_triggers = wrapped
    try:
        yield
    finally:
        if owned:
            hero_class.cast_triggers = original
        else:
            delattr(hero_class, "cast_triggers")


def cast_contexts(events):
    """Replay deltas and yield independent pre-resolution contexts."""
    active = {}
    for event in events:
        kind = event["kind"]
        if kind == "entered":
            active[event["id"]] = event["card"]
        elif kind == "left":
            if event["id"] not in active:
                raise ValueError("Exit without observed entry")
            del active[event["id"]]
        elif kind == "cast":
            yield event, frozenset(active.values())
        else:
            raise ValueError("Unknown event " + kind)
