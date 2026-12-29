# Zurgo N300 plausibility review

This review uses the existing B3/B4 sample and the handoff
[PLAY_AND_EDGE_CASES.md](PLAY_AND_EDGE_CASES.md) from
`docs/zurgo-play-plausibility-20261229`. All 96 distinct submitted cards have
a role assessment and a separate code finding. The combined data are in
[combined.csv](results/n300-plausibility/combined.csv). The bracket reports
include the findings alongside the measurements.

## Interpretation

High concern prioritises checking execution. Watch indicates a narrower
question. No clear concern means no specific suppression signal was identified.
Insufficient direct evidence is used mainly for lands. These labels do not
estimate card strength or recommend cuts.

Code status D identifies a gap reproduced by a focused probe. P denotes a
partial implementation or a decision requiring further validation. V denotes
a reviewed path without a specific issue identified. U denotes insufficient
direct evidence for the effect. A code reading is not a full gameplay proof.

B3 won 136/293 (46.4%) and B4 won 47/297 (15.8%). Drawn is recorded access,
including opening hands and tutors. Played is the number of games with a
recorded cast or land event. Fetch targets can be recorded instead of the
fetch itself. T4 is access by turn 4. The commander is not drawn. Technical
incompletes are excluded. These overlapping, conditional samples cannot
establish a causal card effect. No new N300 was run.

## Corrections and priorities

1. Caesar: token-only sacrifice, forced Soldier mode and no reflexive choice
   of two modes. The damage mode is implemented as life loss. The focused
   nontoken probe fails.
2. Redoubled and Caesar: trigger resolution follows board insertion order.
   The focused probe produces three versus four surviving tokens with the
   same cards in different insertion order. Caesar's reflexive trigger must
   resolve before Redoubled to copy the Soldiers it creates. Other boards
   can favour the opposite order.
3. Skullclamp: the pilot equips only tokens with current toughness one.
   The focused nontoken probe fails. Zero-toughness deaths do not count as
   sacrifice.
4. Firebender: the focused Adeline probe misses the quest counter when
   another creature attacks. Attack-caused abilities can trigger without
   their source attacking.
5. Voice: the inherited answer hook already suppresses responses during
   your turn. It also suppresses legal abilities in the abstract model.
6. Mardu: exile selection excludes tokens and prefers noncommanders.
   Compare Zurgo and other legal targets, including legend-rule consequences.
7. Zurgo: fixed commander priority does not compare outlet-first, token-first
   and mana-engine lines. A turn-four or turn-five commander can be better.
   Compare actual legal mana and damage/draw windows. Opponents need not
   block small attackers.
8. Reconnaissance: sacrifice before damage, after damage, untap after damage
   and delayed sacrifice have different outcomes. The inherited end-combat
   policy uses a fixed order and focuses on delayed tokens.
9. Ajani, Sephiroth, Hammers, Ocelot, token multipliers and Rooms require
   additional state-specific checks described in the per-card findings.
10. Protection and outlets: compare legal windows, resource costs and actual
    use. Low play frequency can be correct for a reactive spell.

## Evidence

Run `python3 -m unittest projects.zurgo.plausibility_edge_tests -v` for the
focused probes. Three expected failures document unresolved behaviour for
Caesar, Skullclamp and Firebender. The other probes check inherited Voice
restriction, Zurgo exile draws and board-order dependence. Expected failures
are open gaps and do not certify the pilot.

Run `python3 -m unittest projects.zurgo.plausibility_review_tests
projects.zurgo.plausibility_edge_tests projects.zurgo.full_tests
projects.zurgo.integration_tests projects.zurgo.resolution_tests
projects.zurgo.pilot_review_tests -q` from the repository root as one command.

No engine, opponent, pilot or submitted deck changes were made. The findings
are candidates for subsequent implementation and targeted validation.
