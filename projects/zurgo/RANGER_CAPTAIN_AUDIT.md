# Ranger-Captain of Eos

Ranger-Captain is a testboard candidate, not part of the N1000 baseline.
Its enters ability searches the library for one creature with mana value 1
or less, reveals it, puts it into hand and shuffles. The pilot now ranks
legal targets by board context and records the reveal. It prefers early
Esper Sentinel, Ocelot Pride with life-gain support, or Stadium Headliner
for mobilize. Ragavan is more attractive against open boards. Viscera Seer
and Carrion Feeder remain legal but are lower-priority sacrifice outlets.

The tested 36-land Zulaport list contains these six targets. The Ranger can
sacrifice itself to prevent opposing noncreature spells for the rest of the
turn. This does not counter spells already on the stack. The pilot's automatic
activation before selected payoff spells is a heuristic.

Tests are in ranger_tutor_tests.py and sideboard_path_tests.py. The baseline
uses the latest Zulaport-for-Warren manifest, with no further cuts or Ranger
addition. The same seeds were replayed after removing an unused, unrequested
Ranger of Eos candidate; outcomes matched. This is one N1000 sample.
