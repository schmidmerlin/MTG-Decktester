# Commander Lab v0.6

Independent experimental snapshot. Original Aragorn and Kastral projects are unchanged. The supplied 100-card list is engine/Aragorn_Main_Deckliste.txt. All 99 library cards are unique; Aragorn starts in the command zone. Katilda is absent as requested by the supplied list.

## Running and stopping

From Lab run python3 -m unittest -q. From engine run PYTHONHASHSEED=0 python3 -m unittest test_cards06 -q. Run PYTHONHASHSEED=0 python3 run06.py from engine for the 300-game weighted B4 evaluation. Existing raw output is protected by exclusive creation; choose a fresh filename or an extracted working copy. report06.py creates the card tables and summary from that output.

Enemy validation defaults to full pods through the model's 30-round limit. Aragorn evaluation explicitly enables stop_on_pilot_loss and records loss immediately. A 30-combat-phase safety ceiling is an error, never a forced win. No ceiling was hit in the final sample.

The weighted schedule independently draws each opponent from Board 30%, Ramp 20%, Artifacts 15%, Graveyard 15%, Spells 10%, Control 10%. Duplicates are allowed. Actual counts vary. Seeds select 75 games in each pilot seat and preserve the legacy B4 seed-bit requirement. Reuse the exact stored schedule for deck comparisons. The random schedule and supplied deck differ from the earlier four-table benchmark.

## Model changes

Board now uses the specified Aurelia prototype, with real commander cost/tax and flying/haste/vigilance, two-colour source payment, paid supporting creatures, Aggravated Assault, Sword of Feast and Famine and Akroma's Will. The three support cards have separate hidden positions among 99 abstract library positions. Unseen positions never enter action scoring. Sword requires player damage, renews land mana, and discards a card or abstract opponent resource. Assault costs five including RR and activates in a main phase. Aurelia's already-triggered extra combat survives removal. Source destruction, equipment removal, board wipes and spell counters have distinct effects. Ordinary bodies and opposing hands remain abstract. B4 Ramp retains its earlier profile. Najeela and Ventmaw were research alternatives, not fully specified additional prototypes.

The original B4 growing combo readiness remains for non-Board profiles. Board has no parallel abstract combo win.

Shared under-pressure evaluation uses the visible board only, after pilot untap and before its natural draw. It records immediate, combat, visible_setup and board flags separately. Combat pressure estimates one opponent's next single combat using greedy blockers, including commander damage. It does not predict every possible extra-combat chain or hidden finisher. A public combo part sets visible_setup. Board disadvantage requires turn five or later, at least three fewer creatures and at least half the count, plus at least six less power and half the power. Damage prevention, future removal and political choices are not fully forecast. These are conservative/heuristic labels, not exact lethal solvers.

The report uses actual unweighted wins. All cards appear in the CSV and static HTML. Conditional drawn/played/T4 ranks require 20 observations. T4 includes the kept hand and natural draws through turn four. Played includes casts that are countered and land plays. Direct tutor access is reported separately. Pressure exposure means a natural draw while the start-turn flag is active. Small pressured counts do not establish card strength or marginal effects.

## Cross-chat reconciliation

Inspected source packages Kastral_V28_Study.zip and Kastral_V29_Results.zip. Retained V20's explicit overrides for combo and token rates; did not revive superseded older 1.7-token settings. Portable flying/reach and artifact/enchantment typing were adapted in Lab/portable_updates.py. B3 has regression coverage here, but no new full B3 deck evaluation.

Latest retrieved Kastral conversation reports also describe later Ephemerate rebound, Clever Concealment, Mirror Entity and Yorion corrections. No newer executable package for those reports was found. These cards are absent from the supplied Aragorn list. Their instructions are recorded separately and were not represented as imported tested code.

Greaves now gives fresh Selvala mana access and a fresh attacker haste, then protects a valuable creature postcombat. Generic card functionality is in engine/card06.py; Aragorn choices are isolated in engine/aragorn_policy06.py. Some choice heuristics remain embedded in the legacy pilot and the new modal-card handlers. Full decoupling of that legacy pilot is unfinished.

## Limits

This is a research prototype, not a complete rules engine. Other opponent profiles retain aggregate mana/rocks and abstract plans. Named support cards have no tutor/redundancy model. Colours of generic creatures are archetype assumptions. Removal of unnamed rocks and some legacy card interactions remain approximations. New-card policy is heuristic. No real-world bracket or power-level calibration is claimed.

Do not compare the new 38.3% win rate causally with previous versions: opponent model, deck and schedule changed. No card cuts/adds or optimisation was performed. Invalid development output was excluded; final raw output has 300 valid games. 35 Lab tests and four card tests passed.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](../docs/GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
