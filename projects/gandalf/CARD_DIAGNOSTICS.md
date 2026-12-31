# Gandalf B3 — four-card diagnostics

## Evidence

The saved exploration contains 3,835 games. We reconstructed all 40 games
where Dragonstorm was played, plus up to eight played games per other card,
for 64 distinct seeds. All 64 outcomes and per-card Drawn/Played/T4 sets
matched the saved records. The original logs did not record search choices
or spell resolutions. These are reconstructed choices using the legacy
PoolCards/StrategicPilot policy, not directly recorded historical events.
Three source hashes differ from the run manifest, so identical aggregate
observations do not prove identical hidden choices. See
[replays](results/card_diagnostics/replays.json).

## Historical metrics

| Card | Drawn WR (N) | Played WR (N) | T4 WR (N) |
|---|---:|---:|---:|
| Step Through | 30.67% (150) | 35.35% (99) | 23.26% (43) |
| Gifts Ungiven | 31.03% (116) | 28.74% (87) | 17.07% (41) |
| Brain Freeze | 33.33% (105) | 25.00% (92) | 16.28% (43) |
| Dragonstorm | 42.65% (136) | 65.00% (40) | 27.27% (44) |

Technical limits are excluded from these denominators. All values are
conditional observations across changing ten-card swaps.

## Step Through

The old pilot only used the sorcery and recomputed targets on resolution.
It did not use Wizardcycling. The new PoolPilot can pay 2, discard Step
Through and search for a Wizard when no useful bounce or playable Wizard
is available. Cycling is not casting. The sorcery now selects two legal
targets on casting and only returns still-legal selected targets on resolution.
The current implementation uses a conservative main-phase cycling heuristic.

## Gifts Ungiven

The old pilot always selected up to four cards by a generic tutor score and
gave the least-valued cards to hand. It did not evaluate recovery from the
graveyard. The new policy considers hand and graveyard value for each split,
then chooses a pile against the least favourable modeled opponent choice.
It searches a bounded shortlist plus available recovery cards. This is a
heuristic, and the opponent's actual choice may differ.

A useful illustrative pile is Mizzix's Mastery, Flashback, Jeskai Revelation
and Jeska's Will. If both recovery cards go to the graveyard, both payoffs
remain in hand. If a recovery card stays in hand, it can access a payoff
in the graveyard, subject to mana and timing. Mizzix's Mastery exiles and
casts a copy. Flashback grants flashback at the card's mana cost. Gale,
Waterdeep Prodigy can also cast a spell of the other type from the graveyard
when its hand-cast trigger applies. Underworld Breach was excluded from the
qualified pool and is not assumed here.

## Brain Freeze

The historical Drawn signal is 35/105, but Played is 23/92 and T4 is 7/43.
Of natural draws without a play, 19/32 won. Of natural draws with a play,
16/73 won. These groups are selected by game state and duration. They do
not establish a causal benefit from holding or casting the card.

The simulator mills three cards per resolution and supports storm copies.
Its opponent library is an abstract count, with no deck-out victory or
opponent graveyard strategy model for this effect. Copies can trigger
supported magecraft abilities, but do not count as casts. The observed
Drawn result is not evidence that milling won those games.

## Dragonstorm

Across 40 reconstructed played games, the pilot put 41 Dragons onto the
battlefield. The reconstructed selections were

- Niv-Mizzet, Parun — 36
- Niv-Mizzet, the Firemind — 3
- Niv-Mizzet, Visionary — 2

One game produced zero Dragons, 37 produced one, and two produced two.
There were 135 reconstructed resolutions including storm copies, 94 with
no Dragon left in the library. The pilot only planned to cast Dragonstorm
when a Dragon was available. Copies search independently and cannot find
a Dragon already removed from the library. Dragons enter without being cast.
The 26/40 played WR is a small, selected sample, not evidence of 135 Dragons
or a guaranteed multi-Dragon finish.

## Verification

The focused tests exercise cycling costs and tutor access, fixed bounce
targets, recovery-aware Gifts splits, storm mill and exhaustion of Dragons.
All 173 Gandalf tests and pool preflight passed. No new statistical cohort
was run. The changed pilot has not been evaluated for win-rate improvement.

From the repository root

    python3 -m unittest discover -s projects/gandalf/tests -q
    python3 -m projects.gandalf.run_pool
    python3 -m projects.gandalf.replay_card_diagnostics --out /tmp/gandalf-replays.json

The replay uses the legacy pilot rather than the revised PoolPilot.
