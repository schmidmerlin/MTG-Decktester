"""Opt-in pilot battlefield observations for package discovery, schema 1."""
from contextlib import contextmanager
from functools import wraps


class PackageContext:
    """One recorder per game. Events contain independent copies of board state."""
    def __init__(self, commander):
        self.commander = commander
        self.events = []
        self.cast_stack = []
        self.entered_ids = set()

    def permanent(self, p, turn):
        entered = p.get("turn")
        return dict(id=p["id"], name=p["n"], entered_turn=entered,
                    age_turns=None if entered is None else turn-entered,
                    land=bool(p.get("land")), creature=bool(p.get("cre")),
                    token=p.get("token"), tapped=bool(p.get("tap")),
                    commander=p["n"] == self.commander)

    def record(self, game, event, **fields):
        self.events.append(dict(sequence=len(self.events)+1, event=event,
                                turn=game.turn, **fields))

    def spell(self, game, name):
        # Called at cast_triggers, after payment and before cast triggers resolve.
        self.record(game, "spell_cast", card=name,
                    board=[self.permanent(p, game.turn) for p in game.board])

    def enter(self, game, p):
        if not isinstance(p, dict) or "id" not in p or p["id"] in self.entered_ids:
            return
        self.entered_ids.add(p["id"])
        name = p["n"]
        # Only link an entry to a matching spell currently resolving.
        frame = next((f for f in reversed(self.cast_stack)
                      if f["name"] == name and f["cast"] and not p.get("token")), None)
        self.record(game, "permanent_entered", permanent=self.permanent(p, game.turn),
                    cast_turn=frame["turn"] if frame else None)

    def result(self, game_id, bracket, outcome):
        return dict(schema=1, game_id=game_id, bracket=bracket,
                    outcome=outcome, events=self.events)


@contextmanager
def observe_packages(game_class, recorder):
    """Install after pilot rules. Use one game at a time per process.

    spell_cast uses the pilot's cast_triggers boundary. Direct board mutations
    bypassing addperm/enter_cre remain unobserved.
    """
    originals = {}
    def install(name, factory):
        if not hasattr(game_class, name):
            raise ValueError("Missing required pilot method " + name)
        original = getattr(game_class, name)
        originals[name] = (name in game_class.__dict__, original)
        setattr(game_class, name, factory(original))

    def cast_wrapper(original):
        @wraps(original)
        def wrapped(game, name, *args, **kwargs):
            frame = dict(name=name, turn=game.turn, cast=False)
            recorder.cast_stack.append(frame)
            try:
                return original(game, name, *args, **kwargs)
            finally:
                recorder.cast_stack.pop()
        return wrapped

    def trigger_wrapper(original):
        @wraps(original)
        def wrapped(game, name, *args, **kwargs):
            if recorder.cast_stack and recorder.cast_stack[-1]["name"] == name:
                recorder.cast_stack[-1]["cast"] = True
            recorder.spell(game, name)
            return original(game, name, *args, **kwargs)
        return wrapped

    def permanent_wrapper(original):
        @wraps(original)
        def wrapped(game, *args, **kwargs):
            result = original(game, *args, **kwargs)
            recorder.enter(game, result)
            return result
        return wrapped

    def creature_wrapper(original):
        @wraps(original)
        def wrapped(game, permanent, *args, **kwargs):
            recorder.enter(game, permanent)
            return original(game, permanent, *args, **kwargs)
        return wrapped

    try:
        install("cast", cast_wrapper)
        install("cast_triggers", trigger_wrapper)
        install("addperm", permanent_wrapper)
        install("enter_cre", creature_wrapper)
        yield recorder
    finally:
        for name, (owned, original) in originals.items():
            if owned:
                setattr(game_class, name, original)
            else:
                delattr(game_class, name)
