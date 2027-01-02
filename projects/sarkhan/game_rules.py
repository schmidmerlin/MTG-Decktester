"""Sarkhan event handlers for the Lab table.

The host must call dragon_entered after a permanent resolves, and cleanup_sarkhan
at cleanup. This module does not by itself implement a complete deck pilot.
"""
from .rules import COMMANDER, snapshot, apply_sarkhan_copy, restore_sarkhan

DRAGON = "Dragon"


class SarkhanEvents:
    def init_sarkhan_events(self):
        self.dragon_pending = []
        self.sarkhan_originals = {}

    def dragon_name(self, piece):
        return getattr(piece, "copied_from", None) or self.labels.get(piece.uid, "")

    def is_dragon(self, piece):
        return DRAGON in getattr(piece, "subtypes", ())

    def queue_dragon_trigger(self, source, callback):
        extra = sum(self.dragon_name(p) == "Roaming Throne" and p is not source
                    and getattr(p, "chosen_type", None) in getattr(source, "subtypes", ())
                    and source.kind == "unit" for p in self.pieces(0))
        self.dragon_pending.extend([callback] * (1 + extra))

    def dragon_entered(self, entering):
        if self.owner(entering) != 0:
            return
        # Terror triggers for every other creature, including non-Dragons.
        for source in list(self.pieces(0)):
            if self.dragon_name(source) == "Terror of the Peaks" and source.uid != entering.uid:
                self.queue_dragon_trigger(source,
                    lambda source=source, entering=entering:
                    self.dragon_damage(source, entering.power))
        if not self.is_dragon(entering):
            return
        name = self.dragon_name(entering)
        for source in list(self.pieces(0)):
            source_name = self.dragon_name(source)
            if source_name == COMMANDER and source.uid != entering.uid:
                # Capture the entering object. If it leaves, use its last known
                # copiable characteristics, represented by this snapshot.
                target = snapshot(entering, name)
                def copy(source=source, target=target):
                    if self.owner(source) != 0 or not self.choose_sarkhan_copy(source, target):
                        return
                    self.sarkhan_originals.setdefault(source.uid, snapshot(source, COMMANDER))
                    apply_sarkhan_copy(source, target)
                    source.subtypes = getattr(target, "subtypes", frozenset({DRAGON}))
                    self.note("sarkhan_copy", source=source.uid, copied=target.name)
                self.queue_dragon_trigger(source, copy)
            if source_name == "Ganax, Astral Hunter":
                self.queue_dragon_trigger(source, lambda: self.make_treasure())
            if source_name == "Sarkhan, Dragon Ascendant":
                def ascend(source=source):
                    if self.owner(source) == 0:
                        source.power += 1
                        source.tough += 1
                        source.subtypes = frozenset(set(source.subtypes) | {"Dragon"})
                        source.traits = tuple(set(source.traits) | {"flying"})
                        source.ascended = True
                self.queue_dragon_trigger(source, ascend)
            if source_name == "Scourge of Valkas":
                def scourge(source=source):
                    count = sum(self.is_dragon(p) for p in self.pieces(0))
                    self.dragon_damage(source, count)
                self.queue_dragon_trigger(source, scourge)
            if source_name == "Dragon Tempest":
                def tempest(entering=entering):
                    count = sum(self.is_dragon(p) for p in self.pieces(0))
                    self.dragon_damage(entering, count)
                self.queue_dragon_trigger(source, tempest)
    def choose_sarkhan_copy(self, source, target):
        # Preserve a stronger current copy. A flying body is valuable when
        # Sarkhan can attack this combat; the cost reduction matters mainly
        # while other Dragon spells remain in hand.
        if self.dragon_name(source) == target.name:
            return False
        # A Goldspan copy has haste and can generate its own Treasure this
        # combat. If both can attack, each Treasure will produce two mana.
        if (target.name == "Goldspan Dragon" and source.uid not in self.sarkhan_originals
                and not source.tapped and any(i for i in self.live())
                and any(self.dragon_name(p) == "Goldspan Dragon" and not p.tapped
                        and ("haste" in p.traits or p.entered < self.players[0].turns)
                        for p in self.pieces(0))):
            return True
        current = source.base_power + 2 * ("flying" in source.base_traits)
        future = target.power + 2 * ("flying" in target.traits)
        if target.name in {"Terror of the Peaks", "Scourge of the Throne",
                           "Ancient Copper Dragon", "Ancient Silver Dragon",
                           "Goldspan Dragon", "Utvara Hellkite", "Twinflame Tyrant"}:
            future += 3
        if source.uid not in self.sarkhan_originals:
            future -= sum("Dragon" in self.data[n]["type_line"].split()
                          for n in getattr(self, "hand", ()) if n in getattr(self, "data", {})) * .5
        return future > current

    def resolve_dragon_events(self):
        processed = 0
        while self.dragon_pending and self.winner is None and self.players[0].alive:
            # Ganax plus Visitor makes each mandatory Treasure trigger create
            # another Dragon. Without a damage or draw payoff the loop is mandatory.
            names = self.names() if hasattr(self, "names") else []
            if (processed >= 32 and "Ganax, Astral Hunter" in names
                    and "Draconic Visitor" in names
                    and not {"Dragon Tempest", "Scourge of Valkas", "Terror of the Peaks",
                             "Kindred Discovery"} & set(names)):
                self.winner, self.reason = -1, "mandatory_loop"
                self.note("draw", reason="mandatory_loop")
                self.dragon_pending.clear()
                return
            self.dragon_pending.pop(0)()
            processed += 1

    def cleanup_sarkhan(self):
        for source in self.pieces(0):
            original = self.sarkhan_originals.get(source.uid)
            if original:
                restore_sarkhan(source, original)
                source.subtypes = frozenset({"Human", "Shaman"})
        self.sarkhan_originals.clear()

    def make_treasure(self):
        raise NotImplementedError("Host must create a Treasure token")

    def dragon_damage(self, source, amount):
        raise NotImplementedError("Host must choose a legal target and deal damage")
