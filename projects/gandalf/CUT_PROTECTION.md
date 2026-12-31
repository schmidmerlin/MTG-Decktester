# Current cut protection

Use `cut_protection.eligible_cuts(reference_main)` when preparing future
Gandalf swaps. It excludes lands, modal lands and cards in
`cut_protection.json`. Apply any additional legality checks after this filter.

The saved protection uses the fixed-four B3 N1000 and B4 N600 reports.
Ranks are recalculated within the same 60 nonland cards, excluding the
commander. A lower rank number is better. Protect every card whose B4 rank
improves, the B4 top 30 (including ties), and previously protected interaction.
Urza's Ruinous Blast, Fellwar Stone and Mana Sculpt are explicitly nominated
for cutting, overriding their protection. Relic of Legends is also eligible.
Eligibility does not itself approve a cut.

The policy is frozen until the user requests a refresh. Historical runs and
their selections remain unchanged. Regenerate the JSON with
`python -m projects.gandalf.cut_protection` from the repository root.
