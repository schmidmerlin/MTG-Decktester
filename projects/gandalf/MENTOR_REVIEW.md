# Gandalf — Mentor and spell review

## Paired B3 test

Monastery Mentor replaced Wizard's Staff in the experimental list. The active
list remains unchanged. Both arms use the same development-first pilot,
seed range 981000–981299, rotating seats and balanced B3 opponents.

| Arm | Wins | Losses | Limits | WR |
|---|---:|---:|---:|---:|
| Reference | 63 | 234 | 3 | 21.21% |
| Mentor | 77 | 220 | 3 | 25.93% |

Paired difference +4.71 percentage points, bootstrap 95% interval
+2.02 to +7.74 pp over 297 valid pairs. 17 loss-to-win and 3 win-to-loss
pairs. Limits excluded. Total 600 games, 300 per arm. Random paths may
diverge after different actions. This is a single replacement, not a
general estimate for all creature counts. The runner saved outcomes only,
so per-card Drawn/Played/T4 metrics are unavailable for this experiment.
See results/mentor-b3-paired/comparison.json and the two outcome files.

## Pilot

Step Through now preserves mana for a counter and defers cycling when a
useful spell is immediately playable. Existing Gifts logic evaluates
recovery and hand value across splits. The Mentor experiment models
noncreature casts, Monk creation and prowess, including existing
trigger multipliers. The revised mentor implementation is experimental.

## Clone shortlist

1. Irenicus's Vile Duplication (3U, sorcery) creates a nonlegendary flying
   copy of a creature you control. First candidate to test.
2. Quantum Misalignment (4U, sorcery) creates a nonlegendary copy and has
   rebound. Test separately because five mana is a substantial commitment.
3. Spark Double (3U, creature) can copy a creature or planeswalker you
   control without the legend drawback. It increases creature count and
   is not a spell for Gandalf's combat trigger.

Nanogene Conversion is excluded per user direction. Ordinary copies such
as Cackling Counterpart and Quasiduplicate do not remove the legend rule.
Double Major is outside Jeskai identity.

## Combat spellslinger candidates

- Third Path Iconoclast (UR) triggers on noncreature spells and makes
  artifact Soldiers.
- Young Pyromancer (1R) makes Elementals on instant/sorcery casts.
- Murmuring Mystic (3U) makes flying Birds on instant/sorcery casts.
- Saheeli, Sublime Artificer (1UR) makes artifact Servos on noncreature
  casts.
- Dualcaster Mage (1RR) copies an instant or sorcery on entry and can
  be used at instant speed. A copy is not a cast for Mentor.
- Talrand, Sky Summoner is already in the tested pool.

These are proposals only. Test one replacement at a time, prioritising
cheap spells and token makers. Avoid removing too many legendary Wizards,
as they determine Gandalf's free-spell ceiling.

## Verification

176 Gandalf tests and pool preflight passed. The experimental runner requires
explicit --execute and caps each arm at 300 games. No other candidates were
simulated in this comparison.
