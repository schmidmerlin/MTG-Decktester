# Gandalf pool corrections

The corrections apply to deck-specific rules and pilot behaviour. The active
deck, historical results, shared core and opponent profiles remain unchanged.

| Card | Correction or verification |
| --- | --- |
| Quantum Misalignment | Rebound recasts leave exile and resolve to the graveyard. |
| Sakashima the Impostor | May copy an opposing creature's observable characteristics. Its paid return is scheduled for the next end step. |
| Mana Drain | Noncommander responses recover mana using the observed spell expenditure. Mana is available at the next own main phase. |
| Ral, Monsoon Mage | Winning a flip returns a new transformed permanent. The ultimate permits free casting of exiled spells. The −2 can remove a small opposing creature. |
| Ashling, Rekindled | Restricted mana colour is selected from visible playable spells. |
| Flashback | Prefers payable, useful graveyard targets. |
| Intuition | Evaluates three-card piles using both hand and graveyard recovery value. |
| Jeska’s Will | Chooses modes at casting and tracks exiled cards. |
| Savage Beating | Chooses between modes when entwine is unaffordable and is deployed after attackers. |

The remaining audited cards retain their existing implementations. Opponent
profiles do not expose complete cards or graveyards. Sakashima copies their
observable characteristics only, and Mana Drain's noncommander mana value is
approximated by the recorded expenditure. Opponent graveyard targets for
Mnemonic Deluge remain unavailable. These limitations can affect comparisons.
The pilot's mode and target scoring remain heuristics.

## Verification

Run `python3 -m unittest discover -s projects/gandalf/tests -q` and
`python3 -m projects.gandalf.run_pool` from the repository root. The new
`test_pool_corrections.py` covers the corrected zone transitions, Ral's free
cast, Ashling's colour choice, Sakashima, Jeska's Will, Intuition, Flashback,
Savage Beating and Mana Drain. Historical win rates predate these changes.
