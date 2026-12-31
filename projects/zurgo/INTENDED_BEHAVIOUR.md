# Zurgo: intended behaviour

## Tutor decisions

The user's instruction is to choose tutors by current scenario, deck needs
and the established high-WR cards. Consider mana, hand, board, timing and
legal targets. Evaluate Demonic Tutor, Vampiric Tutor and Diabolic Intent
with their actual costs and destinations. Skullclamp is a low-performing
default target; do not restore it to first priority. It may still be chosen
when a concrete situation justifies it. Preserve the current user overrides
and explain any proposed change before applying it.

The current scenario policy is documented in [Tutor game-state review](TUTOR_GAMESTATE_REVIEW.md). Use the corrected Played WR as a bounded secondary signal and inspect hand, mana, board, protection and attacking-token sacrifice opportunities.

The current scenario-aware implementation is
`tutor_review_rules.TutorPilot`. Older GcPilot and SideboardRules policies
are historical or fallback paths. A runner must explicitly select and test
the intended pilot. Do not silently switch to a fallback or overwrite
TutorPilot with an older priority list. Test target choice, costs, topdeck
versus hand, and scenario changes through the active game path.

## Access provenance

Drawn and T4 include natural draws and successful fetch targets only.
Other tutors count under Tutor Draw N and WR when the card is actually
received. Direct tutor-to-board effects count as Played. A tutor to hand
counts as Played only if the card is subsequently cast or played.
Preserve source and mode. See [Reporting](../../docs/REPORTING.md).

## Change control

Changes to the intended policy or metric definitions require an explicit
user instruction. Routine bug fixes and regression tests that preserve
the policy can proceed autonomously. Record the affected runner, tests
and evidence. Do not rewrite earlier results using a different definition.


## Zurgo-specific enemy blocking

Only the Zurgo full-list adapter adjusts enemy blocks when Zurgo is on the battlefield. After the shared block proposal, a defender declines a proposed block that would kill an attacking token if the resulting combat is not projected lethal. With a visible sacrifice outlet the shared block decision is retained. Other decks and the shared engine remain unchanged.

This is a heuristic. It does not reassign freed blockers or model every sacrifice cost, first-strike interaction or combat trigger. The shared `blocks` event is recorded before this adjustment. Use the `zurgo_draw_denial` event to identify declined blocks in logs. The actual damage step uses the adjusted blocks.

## Explicit tutor whitelist

The active TutorPilot and BlackTutorPilot may select only names in
`tutor_targets.TUTOR_TARGETS`. The whitelist is applied after each tutor's
legal restrictions. With no legal whitelisted target the pilot declines to
cast the tutor. There is no fallback to arbitrary library cards or lands.

Arabella, Abandoned Doll is a proactive target and Phyrexian Altar is a
sacrifice outlet. Anim Pakal, Thousandth Moon is excluded from tutor
selection. This does not change the decklist or normal casting of Anim Pakal.
Skullclamp remains a situational target with its existing penalty.
The explicit `TUTOR_TARGETS` set in `tutor_targets.py` defines the whitelist.


## High-played-WR target review

The current whitelist excludes ramp and mana-producing sacrifice outlets.
For other targets, the latest B4 whitelist retest's Played WR is the
selection snapshot. Cards below 40% with at least 20 plays were removed.
The 40% cutoff is a practical selection threshold, not a significance test.
Dawn’s Truce and Goblin Bombardment were subsequently excluded by user instruction. The review and counts are recorded in
`tutor_target_review.csv`. The older bounded scoring priors remain unchanged.
Deck construction and ordinary plays are unaffected.

## Scenario priorities

The whitelist remains unchanged. The active tutor policy values development
when the board is sparse, combat finishers when an attack base exists,
and protection when a valuable board lacks an existing shield. Arabella
loses priority when development is already in hand or on the battlefield.
Flawless Maneuver gains value with Zurgo and can be reserved without mana.
Removal requires a visible legal target. The latest B4 Played WR is a
bounded tie-breaker, using the frozen review snapshot. A tutor is held
when the planned target has insufficient value. No hidden hand or library
order is used for scoring. These are heuristics and require a new
statistical run to measure their effect.
