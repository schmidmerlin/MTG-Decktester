# Gandalf B3 — qualified pool and development-first pilot

The qualification uses WR Drawn from the saved B3 exploration, with a strict
cutoff below 30%. The original 191-card report and active 99-card list plus
commander remain unchanged. The reference list can still contain a card
excluded from future candidate selection. The commander has no Drawn value.

The candidate pool now contains 74 cards, down from 91. Fourteen candidates
fell below 30% and three more were removed by the extra-turn limit. Raugrin
Triome also falls below 30% in the reference list (27.35% over 2,190 Drawn).
It is marked ineligible for future candidate selection, and remains in the
active reference list.

## Removed candidates below 30%

| Card | WR Drawn | N |
|---|---:|---:|
| Curiosity | 26.83% | 123 |
| Enlightened Tutor | 28.32% | 113 |
| Gandalf of the Secret Fire | 28.57% | 119 |
| Lotus Petal | 28.69% | 122 |
| Minamo, School at Water's Edge | 23.97% | 121 |
| Narset, Parter of Veils | 18.26% | 115 |
| Niv-Mizzet, Visionary | 24.11% | 112 |
| Niv-Mizzet, the Firemind | 29.73% | 111 |
| Raff, Weatherlight Stalwart | 28.45% | 116 |
| Recurring Insight | 26.55% | 113 |
| Teferi's Protection | 11.50% | 113 |
| Underworld Breach | 27.88% | 104 |
| Windfall | 28.07% | 114 |
| Wooded Foothills | 27.50% | 120 |

## Extra turns

Retain Temporal Manipulation (40.00%, N=100), Time Stretch (38.10%, N=105)
and Karn's Temporal Sundering (36.28%, N=113). Karn's legendary sorcery
fits the commander and offers a bounce effect. Remove Nexus of Fate
(36.30%, N=135), Time Warp (34.15%, N=123) and Capture of Jingzhou
(30.00%, N=100). These are pool alternatives, with at most one extra-turn
spell per tested list under the existing legality constraint.

The complete frozen qualification is in pool_qualification.json. The
qualification script reproduces it from the saved cohort. Conditional WRs
are affected by other swaps and play decisions, especially lands, and are
not individual causal effects.

## Decision policy

The previous policy favoured expensive spells and assigned relatively
static values to many permanents. The new PoolPilot policy prioritises
legendary Wizards and engine creatures during development, with mana
development taking precedence when land drops stall. Tutors also favour
Wizards and value pieces during setup.

Before the finishing stage, card and board value receive extra priority.
Gandalf is favoured when a useful legal spell can be deployed in combat.
Finishers are held until turn 6 or later with at least three Wizards,
including two legendary Wizards. From turn 8, extra turns may also be used
to rebuild a depleted board. Counters and reactive removal retain their
existing timing and legality checks.

These thresholds are pilot heuristics. Their effect on win rate has not
been established. The new policy applies to future run_pool runs. Historical
results are preserved and cannot be resumed under a different policy or pool.
No new statistical simulation was run for this change.

## Verification

Run python3 -m unittest discover -s projects/gandalf/tests -q and
python3 -m projects.gandalf.run_pool for the preflight. Focused tests cover
pool exclusions, Wizard-first main-phase choices, free-spell selection,
late recovery, tutor priorities, stalled mana and resume identity.
