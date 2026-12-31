# Zurgo: intended behaviour

## Tutor decisions

The user's instruction is to choose tutors by current scenario, deck needs
and the established high-WR cards. Consider mana, hand, board, timing and
legal targets. Evaluate Demonic Tutor, Vampiric Tutor and Diabolic Intent
with their actual costs and destinations. Skullclamp is a low-performing
default target; do not restore it to first priority. It may still be chosen
when a concrete situation justifies it. Preserve the current user overrides
and explain any proposed change before applying it.

The current scenario-aware implementation is
`tutor_review_rules.TutorPilot`. Older GcPilot and SideboardRules policies
are historical or fallback paths. A runner must explicitly select and test
the intended pilot. Do not silently switch to a fallback or overwrite
TutorPilot with an older priority list. Test target choice, costs, topdeck
versus hand, and scenario changes through the active game path.

## Access provenance

Tutor draws count in Drawn and, when received by the cutoff, T4.
Report Tutor Draw N and WR separately for the same actual tutor access.
A tutor alone does not count as Played. Successfully fetched lands count
in Drawn, Played and T4 when early enough. Preserve natural-only access,
source and mode for audit. See [Reporting](../../docs/REPORTING.md).
Search previews do not count as resolved access.

## Change control

Changes to the intended policy or metric definitions require an explicit
user instruction. Routine bug fixes and regression tests that preserve
the policy can proceed autonomously. Record the affected runner, tests
and evidence. Do not rewrite earlier results using a different definition.
