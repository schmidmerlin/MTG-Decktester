"""Early setup policy for the incrementally supported game path."""
ROCKS = ('Sol Ring', 'Arcane Signet', 'Talisman of Conviction', 'Talisman of Hierarchy')
CREATURES = ('Stadium Headliner', 'Voice of Victory', 'Isshin, Two Heavens as One')
ENGINE_PIECES = ('Delney, Streetwise Lookout', 'Mondrak, Glory Dominus',
                 'Purphoros, God of the Forge', 'General Kreat, the Boltbringer',
                 'Elas il-Kor, Sadistic Pilgrim', 'Pitiless Plunderer', 'Mayhem Devil',
                 'Arabella, Abandoned Doll', 'Anim Pakal, Thousandth Moon',
                 'Adeline, Resplendent Cathar', 'Ainok Strike Leader',
                 'Goblin Bombardment', "Ashnod's Altar", 'Phyrexian Altar',
                 'Viscera Seer', 'Warren Soultrader', 'Reconnaissance', 'Dolmen Gate')
SUPPORTED = frozenset((*ENGINE_PIECES,)) | frozenset((*ROCKS, *CREATURES, 'Zurgo Stormrender', 'Rising of the Day', "Warleader's Call", 'Grand Crescendo'))


def candidates(hand, has_commander):
    return ([n for n in ROCKS if n in hand]
            + ([] if has_commander else ['Zurgo Stormrender'])
            + [n for n in ('Rising of the Day', "Warleader's Call", *CREATURES, *ENGINE_PIECES, 'Grand Crescendo') if n in hand])
"""Early setup policy for the incrementally supported game path."""
ROCKS = ('Sol Ring', 'Arcane Signet', 'Talisman of Conviction', 'Talisman of Hierarchy')
CREATURES = ('Stadium Headliner', 'Voice of Victory', 'Isshin, Two Heavens as One')
ENGINE_PIECES = ('Delney, Streetwise Lookout', 'Mondrak, Glory Dominus',
                 'Purphoros, God of the Forge', 'General Kreat, the Boltbringer',
                 'Elas il-Kor, Sadistic Pilgrim', 'Pitiless Plunderer', 'Mayhem Devil',
                 'Arabella, Abandoned Doll', 'Anim Pakal, Thousandth Moon',
                 'Adeline, Resplendent Cathar', 'Ainok Strike Leader',
                 'Goblin Bombardment', "Ashnod's Altar", 'Phyrexian Altar',
                 'Viscera Seer', 'Warren Soultrader', 'Reconnaissance', 'Dolmen Gate')
SUPPORTED = frozenset((*ENGINE_PIECES,)) | frozenset((*ROCKS, *CREATURES, 'Zurgo Stormrender', 'Rising of the Day', "Warleader's Call", 'Grand Crescendo'))


def candidates(hand, has_commander):
    return ([n for n in ROCKS if n in hand]
            + ([] if has_commander else ['Zurgo Stormrender'])
            + [n for n in ('Rising of the Day', "Warleader's Call", *CREATURES, *ENGINE_PIECES, 'Grand Crescendo') if n in hand])
