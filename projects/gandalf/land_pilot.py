"""Land and mana actions for the Gandalf Lab diagnostic path."""
from .mana import (FETCH, LAND_COLORS, ROCKS, Source, casting_cost, enters_tapped,
                   fetch_targets, land_colors, payment_plan)

MODAL_LANDS = {"Sea Gate Restoration": "Sea Gate, Reborn",
               "Sink into Stupor": "Soporific Springs",
               "Valakut Awakening": "Valakut Stoneforge",
               "Sundering Eruption": "Volcanic Fissure"}
MODAL_COLORS = {"Sea Gate, Reborn": "U", "Soporific Springs": "U", "Valakut Stoneforge": "R", "Volcanic Fissure": "R"}


class LandPilot:
    def own_lands(self):
        return [p for p in self.pieces(0) if p.kind == "land"]

    def land_name(self, p):
        return getattr(p, "land_face", self.permanent_name(p))

    def land_sources(self):
        lands = self.own_lands()
        names = [self.land_name(p) for p in lands]
        legendary_colors = {c for p in self.pieces(0)
                            if "Legendary" in self.permanent_data(p).get("type_line", "").split()
                            for c in self.permanent_data(p).get("colors", ())}
        opponent_colors = {c for i in self.live() if i
                           for c in getattr(self.players[i], "profile_colors", "")}
        self.opponent_colors = opponent_colors
        sources = []
        for p in self.pieces(0):
            if p.tapped or p.phased:
                continue
            n = self.permanent_name(p)
            if p.kind == "land":
                face = self.land_name(p)
                if face in MODAL_COLORS:
                    colors = MODAL_COLORS[face]
                elif face in FETCH:
                    continue
                else:
                    others = [self.land_name(q) for q in lands if q is not p]
                    colors = land_colors(face, others, opponent_colors=self.opponent_colors,
                                         legendary_colors=legendary_colors)
                if face == "Shivan Reef":
                    sources.append(Source(p.uid, ("C",)))
                    sources.append(Source(p.uid, tuple("UR"), life=1))
                elif face == "Cavern of Souls":
                    sources.append(Source(p.uid, ("C",)))
                    if getattr(p, "chosen_type", None):
                        sources.append(Source(p.uid, tuple("WUR"), "creature:" + p.chosen_type))
                elif face == "Plaza of Heroes":
                    if colors:
                        sources.append(Source(p.uid, tuple(colors)))
                    sources.append(Source(p.uid, tuple("WUR"), "legendary"))
                elif colors:
                    sources.append(Source(p.uid, tuple(colors), life=int(face in ("City of Brass", "Mana Confluence"))))
            elif n == "Fellwar Stone" and self.opponent_colors:
                sources.append(Source(p.uid, tuple(self.opponent_colors)))
            elif n == "@Treasure" or n == "@Sculpture":
                if n == "@Treasure" or p.entered < self.players[0].turns:
                    sources.append(Source(p.uid, tuple("WURBG")))
            elif n in ROCKS:
                if n.startswith("Talisman"):
                    sources.append(Source(p.uid, ("C",)))
                    sources.append(Source(p.uid, tuple(c for c in ROCKS[n] if c != "C"), life=1))
                else:
                    sources.append(Source(p.uid, ROCKS[n]))
        return sources

    def play_land_face(self, name, *, pay_life=False, chosen_type=None, fetched=False):
        face = MODAL_LANDS.get(name, name)
        if face in FETCH:
            options = fetch_targets(face, self.fixture_library)
            if not options or self.players[0].life <= 1:
                return False
            self.players[0].life -= 1
            wanted = {c for k in getattr(self, "hand", [])
                      for c in self.card_data(k).get("mana_cost", "") if c in "WUR"}
            from .mana import LAND_COLORS
            selected = max(sorted(options), key=lambda k: len(set(LAND_COLORS.get(k, "")) & wanted))
            self.fixture_library.remove(selected)
            self.r.shuffle(self.fixture_library)
            self.note("fetch", card=name, target=selected)
            self.note("land", card=name, fetched=fetched)
            ok = self.play_land_face(selected, pay_life=pay_life, fetched=True)
            if ok:
                self.note("access", card=selected, source="fetch", source_kind="fetch")
                self.note("land", card=selected, fetched=True)
            return ok
        legendary = any("Legendary" in self.permanent_data(p).get("type_line", "").split()
                        and p.kind == "unit" for p in self.pieces(0))
        if face in ("Sea Gate, Reborn", "Soporific Springs", "Volcanic Fissure"):
            tapped, life = not pay_life, 3 if pay_life else 0
        elif face == "Valakut Stoneforge":
            tapped, life = True, 0
        else:
            tapped, life = enters_tapped(face, [self.land_name(p) for p in self.own_lands()],
                                         legendary=legendary, opponents=len(self.live()) - 1,
                                         opponent_lands=sum(self.players[i].lands for i in self.live() if i),
                                         pay_life=pay_life)
        p = self.put(name)
        p.kind, p.card_types, p.land_face, p.tapped = "land", {"land"}, face, tapped
        p.chosen_type = chosen_type
        self.players[0].life -= life
        self.players[0].lands += 1
        if not fetched:
            self.note("land", card=name, tapped=tapped, life=life)
        if face == "Mystic Sanctuary" and not tapped:
            options = [k for k in getattr(self, "graveyard", [])
                       if {"Instant", "Sorcery"} & set(self.data[k]["type_line"].split())]
            if options:
                k = max(options, key=self.tutor_score if hasattr(self, "tutor_score") else lambda k: self.data[k]["cmc"])
                self.graveyard.remove(k)
                self.fixture_library.append(k)
        if face in ("Thundering Falls", "Meticulous Archive", "Elegant Parlor"):
            self.scry_or_surveil(surveil=True)
        return True

    def pay_cost(self, printed, *, free=False, x=0, tax=0, reduction=0, card=None):
        symbols, _ = casting_cost(printed, free=free, x=x, tax=tax, reduction=reduction)
        typ = self.card_data(card)["type_line"].split(" // ")[0] if card else ""
        sources = self.land_sources()
        sources = [s for s in sources if self.players[0].life > s.life]
        plan = payment_plan(symbols, sources, self.mana_pool,
                            legendary="Legendary" in typ.split(), creature="Creature" in typ.split(),
                            noncreature="Creature" not in typ.split(),
                            subtype="Wizard" if "Wizard" in typ.split() else "")
        if plan is None:
            return False
        used, rest = plan
        self.pending_path_scry = False
        self.last_uncounterable = False
        for source, _ in used:
            p = next(p for p in self.pieces(0) if p.uid == source.key)
            n = self.permanent_name(p)
            if n == "Cavern of Souls" and source.restriction.startswith("creature:"):
                self.last_uncounterable = True
            if n == "Path of Ancestry" and card and "Creature" in self.data[card]["type_line"].split():
                self.pending_path_scry = bool({"Wizard", "Avatar"} & set(self.data[card]["type_line"].split()))
        self.last_mana_spent = len(self.mana_pool) + sum(len(out) for _, out in used) - len(rest)
        pieces = {p.uid: p for p in self.pieces(0)}
        for source, _ in used:
            permanent = pieces[source.key]
            permanent.tapped = True
            self.players[0].life -= source.life
            if self.permanent_name(permanent) in ("@Treasure", "@Sculpture"):
                self.remove(permanent, "sacrifice", "mana_ability", 0)
        self.mana_pool[:] = rest
        self.note("paid", card=card, sources=[s.key for s, _ in used], pool=list(rest))
        return True

    def activate_tree_city(self, piece, color):
        if (self.permanent_name(piece) != "Three Tree City" or piece.tapped
                or self.owner(piece) != 0 or color not in "WUR"):
            return False
        chosen = getattr(piece, "chosen_type", None)
        amount = sum(self.has_type(p, chosen) for p in self.units(0)) if chosen else 0
        if not amount:
            return False
        piece.tapped = True
        if not self.pay_cost("{2}"):
            piece.tapped = False
            return False
        self.mana_pool.extend(color * amount)
        self.note("mana_ability", card="Three Tree City", amount=amount, color=color)
        return True

    def activate_izzet_signet(self, piece):
        if self.permanent_name(piece) != "Izzet Signet" or piece.tapped or self.owner(piece) != 0:
            return False
        piece.tapped = True
        if not self.pay_cost("{1}"):
            piece.tapped = False
            return False
        self.mana_pool.extend("UR")
        self.note("mana_ability", card="Izzet Signet", amount=2)
        return True

    def activate_vivi(self, piece, colors):
        if (self.permanent_name(piece) != "Vivi Ornitier" or self.owner(piece) != 0
                or self.active != 0 or getattr(piece, "mana_used_turn", -1) == self.players[0].turns
                or len(colors) != max(0, piece.power) or set(colors) - set("UR")):
            return False
        piece.mana_used_turn = self.players[0].turns
        self.mana_pool.extend(colors)
        self.note("mana_ability", card="Vivi Ornitier", amount=len(colors))
        return True

    def activate_relic_legend(self, relic, legend, color):
        if (self.permanent_name(relic) != "Relic of Legends" or self.owner(relic) != 0
                or self.owner(legend) != 0 or legend.tapped or color not in "WUR"
                or "Legendary" not in self.permanent_data(legend).get("type_line", "").split()
                or legend.kind not in ("unit", "walker")):
            return False
        # The cost taps the legendary creature for Relic's ability. It may
        # therefore be summoning sick.
        legend.tapped = True
        self.mana_pool.append(color)
        self.note("mana_ability", card="Relic of Legends", amount=1)
        return True

    def activate_hall(self, hall, target):
        if (self.permanent_name(hall) != "Hall of Echoes" or self.owner(hall) != 0
                or self.owner(target) != 0 or target.kind != "unit" or target is hall
                or not self.legal(target, "copy", 0)):
            return False
        if not self.pay_cost("{5}"):
            return False
        if hall.uid not in self.copy_snapshots:
            self.copy_snapshots[hall.uid] = (hall, hall.kind, hall.power, hall.tough,
                                             hall.traits, set(hall.card_types))
        hall.copy_name = self.permanent_name(target)
        hall.kind, hall.power, hall.tough = target.kind, target.power, target.tough
        hall.traits, hall.card_types = target.traits, set(target.card_types)
        self.legend_rule_suspended = True
        self.note("copy_permanent", source=hall.uid, target=target.uid)
        return True

    def end_copy_effects(self):
        for hall, kind, power, tough, traits, types in self.copy_snapshots.values():
            if self.owner(hall) == 0:
                del hall.copy_name
                hall.kind, hall.power, hall.tough = kind, power, tough
                hall.traits, hall.card_types = traits, types
        self.copy_snapshots.clear()
        self.legend_rule_suspended = False

    def activate_kaza(self, kaza):
        if (self.permanent_name(kaza) != "Kaza, Roil Chaser" or self.owner(kaza) != 0
                or kaza.tapped or kaza.entered >= self.players[0].turns
                and "haste" not in kaza.traits):
            return False
        kaza.tapped = True
        # This ability uses the Wizard count when it resolves.
        self.next_spell_reduction += self.wizard_count()
        self.note("kaza_reduction", amount=self.wizard_count())
        return True

    def spell_reduction(self, card):
        from .rules import spell_type
        if not {"Instant", "Sorcery"} & set(spell_type(self.card_data(card)).split()):
            return 0
        reduction = self.next_spell_reduction
        for p in self.pieces(0):
            name = self.permanent_name(p)
            if name in ("Archmage of Runes", "Ral, Monsoon Mage", "Baral, Chief of Compliance") and not getattr(p, "face", 0):
                reduction += 1
            if name == "Stenn, Paranoid Partisan" and getattr(p, "chosen_card_type", "") in spell_type(self.card_data(card)).split():
                reduction += 1
            if name == "Glamdring, Foe-hammer":
                equipped = next((q for q in self.units(0) if q.uid == p.attached_to), None)
                reduction += max(0, equipped.power) if equipped else 0
        return reduction


    def scry_or_surveil(self, *, surveil=False):
        library = getattr(self, "fixture_library", [])
        if not library:
            return
        top = library[-1]
        if self.data[top]["cmc"] >= 5 and len(self.own_lands()) < 5:
            library.pop()
            if surveil:
                self.graveyard.append(top)
            else:
                library.insert(0, top)
        self.note("surveil" if surveil else "scry", amount=1)

    def protect_with_plaza(self, target):
        plaza = next((p for p in self.own_lands()
                      if self.permanent_name(p) == "Plaza of Heroes" and not p.tapped), None)
        if (plaza is None or self.owner(target) != 0 or target.kind != "unit"
                or "Legendary" not in self.permanent_data(target).get("type_line", "").split()):
            return False
        plaza.tapped = True
        if not self.pay_cost("{3}"):
            plaza.tapped = False
            return False
        self.remove(plaza, "exile", "Plaza of Heroes", 0)
        target.shield = "hexproof"
        self.boost(target, traits=("indestructible",))
        return True
