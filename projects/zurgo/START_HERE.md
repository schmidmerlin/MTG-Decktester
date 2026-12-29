# Zurgo integration and test assignment

Read AGENTS.md, docs/NEW_DECK_CHAT.md, docs/DECK_SWITCH.md,
docs/POOL_WORKFLOW.md, projects/zurgo/INSIGHTS.md and
templates/deck_project/README.md. Inspect the working
projects/aragorn/reference_adapter.py and its existing game path first.
Use the copyable shell structure already present here. Keep this deck's
own inputs and policy. Do not copy Aragorn's deck or priorities.

## Work order

1. Inspect current main and the Zurgo work on
   codex/zurgo-integration (previously 2d40847). Review the branch diff and
   relevant tests. Reuse correct reusable mechanics after checking them
   against the existing engine and card text. The branch is incomplete and
   its standalone tests do not prove playable integration. Do not merge
   the whole branch blindly or restart from scratch.
2. Validate deck.txt, card_registry.csv and cards.json. Preserve the submitted
   99 plus commander. Check split and double-faced cards, basic land counts,
   identity and card text. Record any discrepancy before changing the list.
3. Extend the existing Python game loop with a Zurgo adapter and deck policy.
   Reuse shared mana, combat, targeting and opponent profiles. Keep reusable
   rules shared and Zurgo priorities in projects/zurgo. Do not switch to Forge
   or another engine without explicit instruction. Connect actions to real
   state changes and replan after resolution. Replace the empty adapter only
   when it executes the selected deck.
4. Implement and test all cards in the selected list, including the cases in
   INSIGHTS.md. Validate positive and negative cases for costs, targets,
   triggers, mobilize, copied legends, delayed sacrifice, combat timing,
   protection, free spells, Room unlocking and transformed cards. Exercise
   the real adapter, register executable checks and make preflight fail
   closed for missing behaviour. Preserve shared-engine regression tests.
5. Run ten diagnostic games and inspect actual card decisions and outcomes.
   Fix problems and repeat affected checks. Then run a longer diagnostic
   validation and inspect coverage, failures and sequencing. Keep model
   settings fixed within each run and identify technical limits separately.
6. Once confidence is sufficient, run N300 for B3 and N300 for B4 under
   the same validated model. Use actual wins, report draws, limits and
   errors separately. Preserve seeds, seat schedule and fingerprints.
   If material errors remain, diagnose and fix them before producing the
   final samples. No deck optimisation or silent card changes.
7. Produce full reports under docs/REPORTING.md, including all cards,
   sample sizes and limitations. Publish HTML per docs/GITHUB_PAGES.md
   and verify the deployment. Report both brackets and the tested commit.

## Progress and scope

Continue independently through the authorised work. A plan, isolated
component test or passing deck count is an intermediate result. Report a
genuine blocker with its exact error, attempted recovery and remaining work.
Do not send routine intermediate updates if the user asks for completion only.
Keep other projects and historical results intact. Report material changes
to shared behaviour for central review. Do not change unrelated deck policies.
