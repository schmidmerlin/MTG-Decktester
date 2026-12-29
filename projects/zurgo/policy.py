"""Early setup policy for the incrementally supported game path."""
ROCKS = ('Sol Ring', 'Arcane Signet', 'Talisman of Conviction', 'Talisman of Hierarchy')
CREATURES = ('Stadium Headliner', 'Voice of Victory', 'Isshin, Two Heavens as One')
SUPPORTED = frozenset((*ROCKS, *CREATURES, 'Zurgo Stormrender', 'Rising of the Day', "Warleader's Call", 'Grand Crescendo'))


def candidates(hand, has_commander):
    return ([n for n in ROCKS if n in hand]
            + ([] if has_commander else ['Zurgo Stormrender'])
            + [n for n in ('Rising of the Day', "Warleader's Call", *CREATURES, 'Grand Crescendo') if n in hand])
