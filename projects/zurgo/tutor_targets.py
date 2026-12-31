"""Explicit Zurgo tutor targets and the roles used by the pilot."""
FINISHERS = frozenset({
    'Aurelia, the Warleader', 'Blade Historian', 'Karlach, Fury of Avernus',
})
PROACTIVE = frozenset({
    'Adeline, Resplendent Cathar', "Caesar, Legion's Emperor",
    'Ainok Strike Leader', 'Hero of Bladehold', 'Battle Angels of Tyr',
    'Voice of Victory', 'Arabella, Abandoned Doll',
})
TOKEN_ENGINES = PROACTIVE | {
    'Zurgo Stormrender', 'General Kreat, the Boltbringer',
    'Stadium Headliner', 'Ocelot Pride',
}
OUTLETS = frozenset({
    'Viscera Seer', 'Phyrexian Altar', "Ashnod's Altar",
    'Warren Soultrader', 'Goblin Bombardment', 'Phyrexian Tower',
})
PROTECTION = frozenset({
    'Flawless Maneuver', "Teferi's Protection", 'Flare of Fortitude',
    "Dawn's Truce", 'Deflecting Swat',
})
RAMP = frozenset({
    'Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
    'Talisman of Hierarchy', "Jeska's Will",
})
DEATH = frozenset({'Blood Artist', 'Elas il-Kor, Sadistic Pilgrim', 'Marionette Apprentice'})
INTERACTION = frozenset({
    'Swords to Plowshares', 'Anguished Unmaking', 'Dire Tactics',
    'Untimely Malfunction',
})
# Skullclamp remains available for situational use with a token board.
# Zurgo is in the command zone and cannot be found in the library.
TUTOR_TARGETS = (FINISHERS | PROACTIVE | TOKEN_ENGINES | OUTLETS | PROTECTION
                 | RAMP | DEATH | INTERACTION | {'Skullclamp'}) - {'Zurgo Stormrender'}
