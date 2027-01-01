# Sarkhan B3

Submitted baseline: baseline.txt (100 cards including separate commander). No changes approved. B3 only.

## Strategy hypotheses

Sarkhan reduces generic mana costs of Dragon spells by one and may copy an entering Dragon until end of turn. Prioritise early mana development, then Dragons with impactful entry or attack abilities. Copy timing matters: copying does not cause an additional enters trigger. A copy retains existing counters and tapped status. See Wizards' March of the Machine: The Aftermath release notes.

Combat with flying Dragons and damage triggers from Dragon Tempest, Scourge of Valkas and Terror of the Peaks are primary paths. Hellkite Tyrant offers a separate conditional win. Treasure production can accelerate later threats. These are hypotheses pending simulation.

## Validation status

Full Oracle verification, game-path implementation and pilot validation remain open. No statistical games have been run. Do not mark the pool ready until executable game-path tests pass. Preserve the shared core and opponent profiles.

## Planned sequence

1. Verify all Oracle texts, legality, MDFC faces and card names.
2. Implement missing deck-specific paths and focused tests, including copy effects, token replacement, triggers, cost reductions and legendary interactions.
3. Run diagnostic games and review sequencing, combat and protection.
4. After preflight, run B3 baseline N300 and report every card using docs/REPORTING.md. Further swaps require a scoped design and budget check.
