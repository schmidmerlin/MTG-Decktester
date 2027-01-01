"""Sarkhan land faces and conditional mana rules for the Lab pilot."""
from dataclasses import dataclass
from projects.gandalf.mana import Source, casting_cost, payment_plan

MODAL = {
    "Sea Gate Restoration": ("Sea Gate, Reborn", "U", 3),
    "Sink into Stupor": ("Soporific Springs", "U", 3),
    "Shatterskull Smashing": ("Shatterskull, the Hammer Pass", "R", 3),
    "Valakut Awakening": ("Valakut Stoneforge", "R", 0),
}
BASICS = {"Island": "U", "Mountain": "R"}
DUALS = {
    "Steam Vents": "UR", "Shivan Reef": "UR", "Scorched Geyser": "UR",
    "Thundering Falls": "UR", "Turbulent Springs": "UR", "Training Center": "UR",
    "Stormcarved Coast": "UR", "Sulfur Falls": "UR", "Cascade Bluffs": "C",
    "Riverpyre Verge": "R", "Riverglide Pathway": "U", "Fiery Islet": "UR",
    "Command Tower": "UR", "Cavern of Souls": "C", "Haven of the Spirit Dragon": "C",
    "Maelstrom of the Spirit Dragon": "C", "Three Tree City": "C",
    "Arena of Glory": "R", "Cori Mountain Monastery": "R", "Mistrise Village": "U",
    "Otawara, Soaring City": "U", "Prismatic Vista": "", "Scalding Tarn": "",
}
TYPES = {"Island": {"Island"}, "Mountain": {"Mountain"},
         **{n: {"Island", "Mountain"} for n in
            ("Steam Vents", "Scorched Geyser", "Thundering Falls", "Turbulent Springs")}}
FETCH = {"Prismatic Vista": {"Basic"}, "Scalding Tarn": {"Island", "Mountain"}}


def land_colors(name, other_lands):
    if name in MODAL:
        return MODAL[name][1]
    colors = BASICS.get(name, DUALS.get(name, ""))
    types = set().union(*(TYPES.get(n, set()) for n in other_lands))
    if name == "Riverpyre Verge" and types & {"Island", "Mountain"}:
        colors += "U"
    return colors


def enters_tapped(name, lands, *, opponents=3, opponent_lands=0, pay_life=False):
    types = set().union(*(TYPES.get(n, set()) for n in lands))
    if name in FETCH:
        raise ValueError("Fetch lands require an activation")
    if name in MODAL:
        life = MODAL[name][2]
        return (not (pay_life and life), life if pay_life else 0) if life else (True, 0)
    if name == "Steam Vents":
        return not pay_life, 2 if pay_life else 0
    if name == "Thundering Falls":
        return True, 0
    if name == "Scorched Geyser":
        return sum(n in BASICS for n in lands) < 2, 0
    if name == "Turbulent Springs":
        return opponent_lands < 8, 0
    if name == "Training Center":
        return opponents < 2, 0
    if name == "Stormcarved Coast":
        return len(lands) < 2, 0
    if name == "Sulfur Falls":
        return not bool(types & {"Island", "Mountain"}), 0
    if name == "Arena of Glory":
        return "Mountain" not in types, 0
    if name == "Cori Mountain Monastery":
        return "Island" not in types, 0
    if name == "Mistrise Village":
        return "Mountain" not in types, 0
    if name not in DUALS and name not in BASICS:
        raise KeyError(name)
    return False, 0


def fetch_targets(name, library):
    required = FETCH[name]
    return [n for n in library if (n in BASICS if "Basic" in required
                                     else bool(TYPES.get(n, set()) & required))]


def restricted_sources(name, uid, *, dragons=0, opponents_colors="UR", chosen="Dragon"):
    """Additional restricted outputs. The host must implement activation costs."""
    if name in ("Haven of the Spirit Dragon", "Maelstrom of the Spirit Dragon"):
        return [Source(uid, ("C",)), Source(uid, tuple("UR"), "creature:Dragon")]
    if name == "Cavern of Souls":
        return [Source(uid, ("C",)), Source(uid, tuple("UR"), "creature:" + chosen)]
    if name == "Three Tree City":
        return [Source(uid, ("C",))]  # filtering ability requires two other mana
    if name == "Carnelian Orb of Dragonkind":
        return [Source(uid, ("R",), "creature:Dragon")]
    if name == "Fellwar Stone":
        return [Source(uid, tuple(opponents_colors))] if opponents_colors else []
    return []


def filtered_payment(symbols, sources, pool, filters, **spell):
    """Plan payments including one filtering activation per selected permanent.

    filters are (uid, input symbols, possible outputs). Inputs are paid before
    the filter is tapped, so a filter cannot fund its own activation.
    """
    from itertools import permutations
    direct = payment_plan(symbols, sources, pool, **spell)
    if direct is not None:
        return direct

    def search(remaining_sources, floating, available, spent):
        result = payment_plan(symbols, remaining_sources, floating, **spell)
        if result is not None:
            used, rest = result
            return spent + used, rest
        for index, (uid, cost, outputs) in enumerate(available):
            others = [s for s in remaining_sources if s.key != uid]
            activation = payment_plan(cost, others, floating)
            if activation is None:
                continue
            used, rest = activation
            used_ids = {s.key for s, _ in used} | {uid}
            rest_sources = [s for s in remaining_sources if s.key not in used_ids]
            rest_filters = [f for f in available if f[0] not in used_ids]
            for output in outputs:
                result = search(rest_sources, tuple(rest) + tuple(output), rest_filters,
                                spent + used + [(Source(uid, (output,)), output)])
                if result is not None:
                    return result
        return None

    return search(list(sources), tuple(pool), list(filters), [])
