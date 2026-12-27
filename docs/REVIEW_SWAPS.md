# Review Swaps

`Review Swaps` is the complete post-test review command. It includes the
pre-retest state, the retest, all tested swaps and subsequent qualification
and user decisions. `Swap Signal Review` is one step within it.

## Workflow

1. Record the deck version, active swapboard, tags, overrides and reasons
   immediately before the retest. Compare these with the previous full-pool
   qualification. Preserve every card and prior result.
2. Record the authorised retest design, pool, bracket, engine, opponents,
   seats, seeds, swap count, land and legality constraints. Run the retest only
   if authorised. If an existing retest is named, reuse it. Report valid
   games, wins, losses, draws, limits and errors separately.
3. Include every tested variant or block with its added and removed sets,
   game counts and deck identifier. Simultaneous swaps are sets of cards.
   Do not invent individual pairs. Record actual individual replacements
   only when they were explicitly tested as pairs.
4. Compare Drawn, Played and T4 with N and rank sum within each compatible
   cohort. Keep full-pool and restricted results separate. Requalify from
   the full pool, then use the retest as a separate evidence source.
5. Apply an optional Drawn cutoff only on explicit instruction. Record the
   reference, exact threshold and scope. Default to the swapboard. The
   Aragorn and Arwen 31.0% reference belongs to its specific B4 run.
6. Perform [Swap Signal Review](SWAP_SIGNAL_REVIEW.md) on Strong swapboard
   cards. Keep high-performing cards Strong even if situational. Move clear
   mixed signals to Uncertain. Ask for confirmation only for a few important
   borderline cards with at least one supportive metric.
7. Apply user overrides and preserve pending decisions. Show all tag changes
   and all proposed, approved and rejected replacements separately. Mark
   excluded cards OUT with reasons and evidence. Update the active pool
   without deleting historical entries. Do not change the deck without
   approval.
8. Publish the complete report with the shared HTML shell and verify GitHub
   Pages. Include the pre/post history and tested swaps. Offer the relevant
   next steps from [SWAP_TESTS.md](SWAP_TESTS.md). Do not start another run
   automatically.

## Required outputs

- A combined, sortable card table with current tags, metrics, N and reasons.
- A card-level history from before the retest through each qualification and
  user override. Label restored tags and keep mainboard changes separate.
- Retest configuration, outcomes and a complete list of tested swap sets.
- A separate decision record for proposed, approved and rejected deck changes.
  If none exist, say so.
- A concise explanation of how the active pool changed and which few
  confirmations remain open.

Never infer individual card effects from conditional win rates or
multi-card swaps. Missing metrics remain blank. Keep incompatible cohorts
separate and retain all original reports.
