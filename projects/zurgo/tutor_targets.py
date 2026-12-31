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
# Selection uses the latest B4 played WR (at least 20 plays, >=40%).
# Unmeasured protection/outlet targets remain provisional. Ramp and mana
# outlets are excluded even when they have another useful role.
TUTOR_TARGETS = frozenset({
    'Anguished Unmaking',
    'Arabella, Abandoned Doll',
    'Aurelia, the Warleader',
    'Battle Angels of Tyr',
    'Blade Historian',
    "Dawn's Truce",
    'Flare of Fortitude',
    'Flawless Maneuver',
    'Goblin Bombardment',
    'Karlach, Fury of Avernus',
    'Untimely Malfunction',
})
