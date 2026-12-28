"""Opt-in board observations for the heuristic pilot. No simulation on import."""
from contextlib import contextmanager
from functools import wraps


class BoardContext:
    """One game per recorder. Snapshots describe observed pilot permanents only."""
    def __init__(self, commander, emit):
        self.commander = commander
        self.emit = emit
        self.sequence = 0

    def snapshot(self, game):
        return dict(
            turn=getattr(game, "turn", None),
            life=getattr(game, "life", None),
            commander_present=any(p["n"] == self.commander for p in game.board),
            board=[dict(id=p["id"], name=p["n"], land=bool(p.get("land")),
                        token=p.get("token"), tapped=bool(p.get("tap")),
                        counters=p.get("counters", 0), entered=p.get("turn"))
                   for p in game.board])

    def record(self, game, event, before=None, **details):
        self.sequence += 1
        after = self.snapshot(game)
        self.emit(dict(schema=1, sequence=self.sequence, event=event, before=before,
                       after=after, **details))


@contextmanager
def observe_board(game_class, recorder):
    """Scope hooks to one worker. Restore original methods even on failure.

    Use the common Game class after pilot rule installation. Overrides that
    bypass these methods are not observed. No opponent board is inferred.
    """
    originals = {}
    for name in ("addperm", "enter_cre", "cast", "pay", "combat", "attacking"):
        if not hasattr(game_class, name):
            continue
        original = getattr(game_class, name)
        originals[name] = (name in game_class.__dict__, original)

        def wrap(method, event):
            @wraps(method)
            def call(game, *args, **kwargs):
                before = recorder.snapshot(game)
                detail = {}
                if event == "cast" and args:
                    detail["card"] = args[0]
                if event == "enter_cre" and args:
                    detail["permanent_id"] = args[0].get("id")
                    detail["card"] = args[0].get("n")
                if event == "pay" and args:
                    plan = args[0]
                    sources, used, _, _ = plan
                    detail["sources"] = [
                        dict(id=sources[i][0].get("id"), name=sources[i][0].get("n"),
                             output=list(output))
                        for i, output in used.items() if sources[i][0] is not None]
                result = method(game, *args, **kwargs)
                if event == "addperm" and isinstance(result, dict):
                    detail.update(permanent_id=result.get("id"), card=result.get("n"))
                recorder.record(game, event, before=before, **detail)
                return result
            return call
        setattr(game_class, name, wrap(original, name))
    try:
        yield recorder
    finally:
        for name, (owned, original) in originals.items():
            if owned:
                setattr(game_class, name, original)
            else:
                delattr(game_class, name)


@contextmanager
def observe_removals(adapter_class, recorder):
    """Observe successful pilot removals; opponent objects are not inferred."""
    owned = "remove" in adapter_class.__dict__
    original = adapter_class.remove

    @wraps(original)
    def remove(table, target, mode, cause, actor):
        game = table.g
        before = recorder.snapshot(game)
        ref = getattr(target, "ref", None)
        result = original(table, target, mode, cause, actor)
        if result and isinstance(ref, dict) and any(p.get("id") == ref.get("id") for p in before["board"]):
            recorder.record(game, "remove", before, permanent_id=ref.get("id"),
                            card=ref.get("n"), mode=mode, cause=cause, actor=actor)
        return result

    adapter_class.remove = remove
    try:
        yield
    finally:
        if owned:
            adapter_class.remove = original
        else:
            delattr(adapter_class, "remove")
