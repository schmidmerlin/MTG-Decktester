# Zurgo follow-up assignment

Continue from codex/zurgo-validation-20261229 at cf9df44. Inspect the current
branch head first. Preserve the submitted deck and existing useful work.
Read START_HERE.md and INSIGHTS.md. The central project chat reviewed the
partial implementation. The game driver remains the critical gap.

## Work order

1. Trace the existing Aragorn game path from reference_adapter.py through its
   runner, game state, casting, combat and B3/B4 table. Identify the smallest
   integration point for Zurgo. Reuse the existing Python engine. Do not
   switch to Forge or create a parallel simulator.
2. Connect a narrow, deterministic game scenario to the Zurgo adapter.
   Exercise actual land play, mana payment, casting, attack declaration,
   token creation and departure through the game path. Use focused tests
   for unsupported cases. The scenario is a development test and cannot
   establish deck win rates.
3. Extend that same path incrementally to the entire submitted list.
   Integrate combat damage and blockers, opponent actions, card effects,
   triggers and timing, protection, sacrifice, Reconnaissance, transformed
   cards and Room doors. Reuse and review the existing helpers. Add the
   necessary shared mechanics and deck-specific policy in their proper
   locations. Test behaviour through the driver as each part is connected.
4. Register executable card checks and complete preflight. Enable
   reference_adapter.task only when the selected deck and both bracket
   profiles are supported. Verify the selected deck actually reaches the
   game loop. No silent fallback to Aragorn or unsupported-card skipping.
5. Run ten diagnostic games and inspect actual decisions and outcomes.
   Repair material errors and repeat affected checks. Run a longer
   diagnostic sample to check sequencing, coverage and technical limits.
6. When the model is sufficiently validated, run N300 for B3 and N300 for
   B4. Freeze conditions within each run. Count actual wins and report draws,
   limits and errors separately. Produce the full reports and publish them
   under docs/GITHUB_PAGES.md. Preserve the deck and record the model version.

## Evidence and progress

At each milestone, record the command, result and what is still unsupported.
If work remains within scope, continue. Report a blocker only when it prevents
further progress after a reasonable recovery attempt. Name the error and the
remaining work. Honour any user instruction to withhold intermediate updates.
Passing isolated tests or adding another helper does not complete integration.
