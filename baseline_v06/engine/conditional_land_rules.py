"""Conditional land abilities for the Mardu land pool.

The caller supplies the current battlefield and the actual mana producible by
other lands. No opponent colours or future draws are inferred here.
"""
from dataclasses import dataclass

TYPES = {
    'Mountain': ('Mountain',), 'Plains': ('Plains',), 'Swamp': ('Swamp',),
    'Blood Crypt': ('Swamp', 'Mountain'), 'Godless Shrine': ('Plains', 'Swamp'),
    'Sacred Foundry': ('Mountain', 'Plains'),
    'Savai Triome': ('Mountain', 'Plains', 'Swamp'),
    'Shadowy Backstreet': ('Plains', 'Swamp'),
}
BASE = {
    'Mountain': 'R', 'Plains': 'W', 'Swamp': 'B', 'Blood Crypt': 'BR',
    'Godless Shrine': 'WB', 'Sacred Foundry': 'RW', 'Savai Triome': 'RWB',
    'Shadowy Backstreet': 'WB', 'Battlefield Forge': 'CRW', 'Caves of Koilos': 'CWB',
    'City of Brass': 'WBR', 'Mana Confluence': 'WBR', 'Command Tower': 'WBR',
    'Luxury Suite': 'BR', 'Spectator Seating': 'RW', 'Vault of Champions': 'WB',
    'Arena of Glory': 'R', 'Blazemire Verge': 'B', 'Bleachbone Verge': 'B',
    'Sunbillow Verge': 'W', 'Eiganjo, Seat of the Empire': 'W',
    "Shizo, Death's Storehouse": 'B', 'Sokenzan, Crucible of Defiance': 'R',
    'Minas Tirith': 'W', 'Phyrexian Tower': 'C', 'Fell Mire': 'B', 'Malakir Mire': 'B',
}
FETCH = {'Arid Mesa': ('Mountain', 'Plains'),
         'Bloodstained Mire': ('Swamp', 'Mountain'),
         'Marsh Flats': ('Plains', 'Swamp')}


# Typed lands and fetches used by the Zurgo mana experiment.
TYPES.update({
    'Elegant Parlor': ('Mountain', 'Plains'), 'Raucous Theater': ('Swamp', 'Mountain'),
    'Turbulent Moor': ('Plains', 'Swamp'), 'Turbulent Steppe': ('Mountain', 'Plains'),
    'Badlands': ('Swamp', 'Mountain'), 'Plateau': ('Mountain', 'Plains'),
    'Scrubland': ('Plains', 'Swamp'),
})
BASE.update({
    'Starting Town': 'C', 'Ancient Tomb': 'C', 'Bojuka Bog': 'B',
    'Dalkovan Encampment': 'W', 'Elegant Parlor': 'RW', 'Nomad Outpost': 'RWB',
    'Raucous Theater': 'BR', 'Shattered Sanctum': 'WB', 'Sundown Pass': 'RW',
    'Turbulent Moor': 'WB', 'Turbulent Steppe': 'RW', 'Vault of the Archangel': 'C',
    'Badlands': 'BR', 'Plateau': 'RW', 'Scrubland': 'WB', 'Gemstone Caverns': 'C',
})
FETCH.update({
    'Wooded Foothills': ('Mountain', 'Forest'), 'Verdant Catacombs': ('Swamp', 'Forest'),
    'Windswept Heath': ('Forest', 'Plains'), 'Flooded Strand': ('Plains', 'Island'),
    'Scalding Tarn': ('Island', 'Mountain'), 'Polluted Delta': ('Island', 'Swamp'),
})


@dataclass(frozen=True)
class LandContext:
    battlefield: tuple = ()
    opponents: int = 3
    legendary_creature: bool = False
    opponent_land_colors: frozenset = frozenset()
    other_land_mana: frozenset = frozenset()
    own_turn: int = 1
    opponent_lands: int = 0


def mana_options(name, ctx):
    types = {t for n in ctx.battlefield for t in TYPES.get(n, ())}
    colors = set(BASE.get(name, ''))
    if name == 'Blazemire Verge' and types & {'Swamp', 'Mountain'}:
        colors.add('R')
    if name == 'Bleachbone Verge' and types & {'Plains', 'Swamp'}:
        colors.add('W')
    if name == 'Sunbillow Verge' and types & {'Mountain', 'Plains'}:
        colors.add('R')
    if name == 'Exotic Orchard':
        colors.update(ctx.opponent_land_colors)
    if name == 'Reflecting Pool':
        colors.update(ctx.other_land_mana)
    return frozenset(colors)


def entry(name, ctx, *, pay_life=False):
    """Return tapped status and life paid. Fetches must resolve separately."""
    if name in FETCH:
        raise ValueError('Fetch lands must resolve their ability')
    if name == 'Starting Town':
        return ctx.own_turn > 3, 0
    if name in {'Shattered Sanctum', 'Sundown Pass'}:
        return len(ctx.battlefield) < 2, 0
    if name in {'Turbulent Moor', 'Turbulent Steppe'}:
        return ctx.opponent_lands < 8, 0
    if name == 'Dalkovan Encampment':
        return not any(set(TYPES.get(n, ())) & {'Swamp', 'Mountain'} for n in ctx.battlefield), 0
    if name in {'Savai Triome', 'Shadowy Backstreet', 'Malakir Mire', 'Bojuka Bog',
                'Elegant Parlor', 'Raucous Theater', 'Nomad Outpost'}:
        return True, 0
    if name in {'Blood Crypt', 'Godless Shrine', 'Sacred Foundry'}:
        return not pay_life, 2 if pay_life else 0
    if name == 'Fell Mire':
        return not pay_life, 3 if pay_life else 0
    if name in {'Luxury Suite', 'Spectator Seating', 'Vault of Champions'}:
        return ctx.opponents < 2, 0
    if name == 'Arena of Glory':
        return not any('Mountain' in TYPES.get(n, ()) for n in ctx.battlefield), 0
    if name == 'Minas Tirith':
        return not ctx.legendary_creature, 0
    if name not in BASE and name not in {'Exotic Orchard', 'Reflecting Pool'}:
        raise ValueError('Unknown land: ' + name)
    return False, 0


def fetch_targets(name, library):
    if name not in FETCH:
        raise ValueError(name)
    return [n for n in library if set(TYPES.get(n, ())) & set(FETCH[name])]
