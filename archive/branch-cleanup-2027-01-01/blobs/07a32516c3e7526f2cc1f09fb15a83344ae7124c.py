"""Executable, restricted Zurgo token interaction kernel.

Handles token creation, the legend rule, sacrifice, and Reconnaissance.
This is a rules component, not a complete Commander game simulator.
"""
from dataclasses import dataclass, replace
from collections import Counter


@dataclass(frozen=True)
class Object:
    uid: int
    name: str
    token: bool = False
    attacking: bool = False
    tapped: bool = False
    legendary: bool = False
    creature: bool = True


class TokenCombat:
    def __init__(self, objects=()):
        self.board = {o.uid: o for o in objects}
        if len(self.board) != len(objects):
            raise ValueError("Duplicate object id")
        self.next_uid = max(self.board, default=0) + 1
        self.draws = 0
        self.life_loss = 0  # per opponent
        self.events = []
        self.pending = []
        self.mana = Counter()
        self.phase = "combat"

    def zurgos(self):
        return [o for o in self.board.values() if o.name == "Zurgo Stormrender"]

    def leave_batch(self, ids, *, sacrifice=False):
        ids = tuple(ids)
        if len(set(ids)) != len(ids) or any(i not in self.board for i in ids):
            raise ValueError("Invalid departure")
        before = list(self.board.values())
        z = [o for o in before if o.name == "Zurgo Stormrender"]
        for uid in ids:
            obj = self.board.pop(uid)
            self.events.append(("sacrifice" if sacrifice else "leave", uid))
            if obj.token and obj.creature:
                self.pending.extend(("draw" if obj.attacking else "drain", x.uid) for x in z)
        self.resolve_triggers()

    def resolve_triggers(self):
        while self.pending:
            effect, source = self.pending.pop()
            if effect == "draw": self.draws += 1
            elif effect == "drain": self.life_loss += 1
            self.events.append((effect, source))

    def create(self, name, count, *, legendary=False, attacking=False,
               multiplier=1, keep=None):
        if count < 0 or multiplier < 1: raise ValueError("Invalid count")
        made = []
        for _ in range(count * multiplier):
            uid = self.next_uid; self.next_uid += 1
            self.board[uid] = Object(uid, name, True, attacking, attacking, legendary)
            made.append(uid)
            self.events.append(("create", uid))
        # State-based actions occur after the creating spell/ability resolves.
        if legendary and made:
            matching = [o.uid for o in self.board.values()
                        if o.legendary and o.name == name]
            if len(matching) > 1:
                survivor = keep if keep in matching else matching[0]
                self.leave_batch([uid for uid in matching if uid != survivor])
        return tuple(made)

    def recon(self, uid):
        o = self.board[uid]
        if self.phase != "combat" or not o.attacking or not o.creature:
            raise ValueError("Not an attacking creature")
        self.board[uid] = replace(o, attacking=False, tapped=False)
        self.events.append(("recon", uid))

    def sacrifice(self, uid, outlet, *, tower_available=True):
        o = self.board[uid]
        if not o.creature: raise ValueError("Not a creature")
        if outlet == "tower" and not tower_available: raise ValueError("Tower tapped")
        if outlet not in ("ashnod", "phyrexian", "tower", "bombardment"):
            raise ValueError("Unknown outlet")
        self.leave_batch([uid], sacrifice=True)
        if outlet == "ashnod": self.mana["C"] += 2
        if outlet == "phyrexian": self.mana["any"] += 1
        if outlet == "tower": self.mana["B"] += 2
        if outlet == "bombardment": self.events.append(("damage_pending", 1))

    def main2(self):
        self.phase = "main2"
        self.mana.clear()
        for uid, o in list(self.board.items()):
            if o.attacking: self.board[uid] = replace(o, attacking=False)
        self.events.append(("phase", "main2"))
