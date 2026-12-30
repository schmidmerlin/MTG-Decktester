"""Deterministic diagnostic of the Zurgo pilot's Mardu commander link."""
from .sideboard_path_tests import table, mana, permanent


def main():
    t = table('Mardu Siegebreaker')
    mana(t)
    assert t.cast_action(t.cmd)
    mardu = permanent(t, 'Mardu Siegebreaker')
    key = t.exiled_links.get(mardu.uid)
    before = dict(link=key, zone=t.zones.locations.get(key),
                  commander_on_board=any(x.commander for x in t.units(0)))
    t.remove(mardu, 'destroy', 'diagnostic', 1)
    after = dict(zone=t.zones.locations.get(t.cmd),
                 commander_on_board=any(x.commander for x in t.units(0)))
    print(dict(before_mardu_leaves=before, after_mardu_leaves=after,
               issue=bool(key and before['zone'] != 'exile')))


if __name__ == '__main__':
    main()
