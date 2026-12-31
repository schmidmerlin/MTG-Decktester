"""Jeskai mana and land rules for the Gandalf pilot."""
from dataclasses import dataclass
from .rules import cost_symbols

FETCH = {"Arid Mesa": {"Mountain", "Plains"}, "Flooded Strand": {"Plains", "Island"},
         "Scalding Tarn": {"Island", "Mountain"}}
TYPES = {
    "Island": {"Island"}, "Mountain": {"Mountain"}, "Plains": {"Plains"},
    "Hallowed Fountain": {"Plains", "Island"}, "Sacred Foundry": {"Mountain", "Plains"},
    "Steam Vents": {"Island", "Mountain"}, "Raugrin Triome": {"Island", "Mountain", "Plains"},
    "Mystic Sanctuary": {"Island"}, "Thundering Falls": {"Island", "Mountain"},
    "Turbulent Springs": {"Island", "Mountain"},
}
LAND_COLORS = {
    "Sea Gate, Reborn": "U", "Soporific Springs": "U", "Valakut Stoneforge": "R",
    "Island": "U", "Mountain": "R", "Plains": "W", "Hallowed Fountain": "WU",
    "Sacred Foundry": "RW", "Steam Vents": "UR", "Raugrin Triome": "URW",
    "Mystic Sanctuary": "U", "Thundering Falls": "UR", "Turbulent Springs": "UR",
    "Cavern of Souls": "C", "City of Brass": "WUR", "Command Tower": "WUR",
    "Deserted Beach": "WU", "Eiganjo, Seat of the Empire": "W", "Exotic Orchard": "",
    "Hall of Echoes": "C", "Mana Confluence": "WUR", "Minas Tirith": "W",
    "Mystic Monastery": "WUR", "Otawara, Soaring City": "U", "Path of Ancestry": "WUR",
    "Plaza of Heroes": "C", "Reflecting Pool": "", "Riptide Laboratory": "C",
    "Riverpyre Verge": "R", "Sea of Clouds": "WU", "Spectator Seating": "RW",
    "Stormcarved Coast": "UR", "Sunbillow Verge": "W", "Sundown Pass": "RW",
    "Three Tree City": "C", "Training Center": "UR",
}
ROCKS = {"Sol Ring": ("CC",), "Arcane Signet": ("W", "U", "R"),
         "Talisman of Conviction": ("C", "R", "W"), "Talisman of Creativity": ("C", "U", "R"),
         "Talisman of Progress": ("C", "W", "U"), "Relic of Legends": ("W", "U", "R")}

FETCH.update({"Marsh Flats": {"Plains", "Swamp"}, "Bloodstained Mire": {"Swamp", "Mountain"},
              "Misty Rainforest": {"Forest", "Island"},
              "Polluted Delta": {"Swamp", "Island"},
              "Windswept Heath": {"Forest", "Plains"},
              "Wooded Foothills": {"Mountain", "Forest"}})
TYPES.update({"Plateau": {"Mountain", "Plains"}, "Tundra": {"Plains", "Island"},
              "Volcanic Island": {"Island", "Mountain"},
              "Turbulent Shore": {"Plains", "Island"}})
LAND_COLORS.update({"Plateau": "RW", "Tundra": "WU", "Volcanic Island": "UR",
                    "Turbulent Shore": "WU", "Shivan Reef": "UR", "Volcanic Fissure": "R", "Minamo, School at Water's Edge": "U"})


TYPES.update({"Meticulous Archive": {"Plains", "Island"}, "Elegant Parlor": {"Mountain", "Plains"}})
LAND_COLORS.update({"Spirebluff Canal": "UR", "Seachrome Coast": "WU", "Inspiring Vantage": "RW",
                    "Meticulous Archive": "WU", "Elegant Parlor": "RW"})


def enters_tapped(name, lands, *, legendary=False, opponents=3, opponent_lands=0, pay_life=False):
    if name in FETCH:
        raise ValueError("Fetch must resolve its activated ability")
    if name in ("Hallowed Fountain", "Sacred Foundry", "Steam Vents"):
        return (not pay_life, 2 if pay_life else 0)
    if name in ("Raugrin Triome", "Mystic Monastery", "Path of Ancestry", "Thundering Falls", "Meticulous Archive", "Elegant Parlor"):
        return True, 0
    if name in ("Spirebluff Canal", "Seachrome Coast", "Inspiring Vantage"):
        return len(lands) > 2, 0
    if name in ("Deserted Beach", "Stormcarved Coast", "Sundown Pass"):
        return len(lands) < 2, 0
    if name in ("Sea of Clouds", "Spectator Seating", "Training Center"):
        return opponents < 2, 0
    if name == "Mystic Sanctuary":
        return sum("Island" in TYPES.get(n, ()) for n in lands) < 3, 0
    if name == "Minas Tirith":
        return not legendary, 0
    if name in ("Turbulent Springs", "Turbulent Shore"):
        return opponent_lands < 8, 0
    if name not in LAND_COLORS:
        raise KeyError(name)
    return False, 0


def land_colors(name, lands, *, opponent_colors=(), legendary_colors=()):
    colors = set(LAND_COLORS[name])
    types = set().union(*(TYPES.get(n, set()) for n in lands)) if lands else set()
    if name == "Riverpyre Verge" and types & {"Island", "Mountain"}:
        colors.add("U")
    if name == "Sunbillow Verge" and types & {"Mountain", "Plains"}:
        colors.add("R")
    if name == "Exotic Orchard":
        colors.update(opponent_colors)
    if name == "Plaza of Heroes":
        colors.update(legendary_colors)
    if name == "Reflecting Pool":
        # Caller supplies other lands, excluding pools. Fetches have no mana ability.
        for n in lands:
            if n not in ("Reflecting Pool", *FETCH):
                colors.update(land_colors(n, [other for other in lands
                                               if other not in ("Reflecting Pool", n)],
                                          opponent_colors=opponent_colors,
                                          legendary_colors=legendary_colors))
    return frozenset(colors)


def fetch_targets(name, library):
    return [n for n in library if TYPES.get(n, set()) & FETCH[name]]


def casting_cost(printed, *, free=False, x=0, tax=0, reduction=0, additional=()):
    """Return symbols for payment. Additional costs are separate from mana cost."""
    if x < 0 or tax < 0 or reduction < 0 or free and x:
        raise ValueError("Invalid cost")
    symbols = [] if free else cost_symbols(printed)
    generic = sum(int(s) for s in symbols if s.isdigit()) + symbols.count("X") * x + tax
    colored = [s for s in symbols if not s.isdigit() and s != "X"]
    generic = max(0, generic - reduction)
    return tuple(([str(generic)] if generic else []) + colored), tuple(additional)


@dataclass(frozen=True)
class Source:
    key: object
    outputs: tuple
    restriction: str = ""
    life: int = 0


def restriction_ok(restriction, *, legendary=False, creature=False, subtype="", noncreature=False):
    return (not restriction or restriction == "legendary" and legendary
            or restriction == "noncreature" and noncreature
            or restriction.startswith("creature:") and creature and subtype == restriction.split(":", 1)[1])


def payment_plan(symbols, sources, pool=(), **spell):
    """Find a legal payment. Source outputs are strings such as 'CC' or 'U'."""
    usable = [s for s in sources if restriction_ok(s.restriction, **spell)]
    generic = sum(int(s) for s in symbols if s.isdigit())
    colors = [s for s in symbols if not s.isdigit()]
    if any(s not in "WURC" for s in colors):
        raise ValueError("Unsupported mana symbol")
    def search(todo, used, available):
        if todo:
            col = todo[0]
            if col in available:
                rest = list(available)
                rest.remove(col)
                result = search(todo[1:], used, rest)
                if result is not None:
                    return result
            for i, src in enumerate(usable):
                if any(j == i for j, _ in used) or any(usable[j].key == src.key for j, _ in used):
                    continue
                for out in src.outputs:
                    if col in out:
                        rest = list(available) + list(out)
                        rest.remove(col)
                        result = search(todo[1:], used + [(i, out)], rest)
                        if result is not None:
                            return result
            return None
        rest = list(available)
        selected = list(used)
        for i in sorted(range(len(usable)), key=lambda j: (len(usable[j].outputs), -max(map(len, usable[j].outputs)))):
            if len(rest) >= generic:
                break
            if any(usable[j].key == usable[i].key for j, _ in selected):
                continue
            out = max(usable[i].outputs, key=len)
            selected.append((i, out))
            rest.extend(out)
        if len(rest) < generic:
            return None
        return [(usable[i], out) for i, out in selected], tuple(rest[generic:])
    return search(colors, [], list(pool))
