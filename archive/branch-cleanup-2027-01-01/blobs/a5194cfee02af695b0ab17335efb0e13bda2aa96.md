# Zurgo N300 plausibility review

The review covers all 96 distinct cards in the submitted list, using the existing
B3 and B4 results. The combined data are in
[combined.csv](results/n300-plausibility/combined.csv). The bracket reports
include the individual rationale and sortable metrics.

High concern means an identifiable decision or implementation constraint could
suppress a card's contribution. Watch indicates a narrower uncertainty.
No clear concern means no specific suppression signal was identified. Lands
are generally marked insufficient direct evidence because access and played
rates do not measure mana efficiency. These are qualitative hypotheses, not
estimated card effects or cut recommendations.

The B3 baseline is 136/293 (46.4%) and B4 is 47/297 (15.8%). Drawn is recorded
access including tutors and opening hands. Played is conditional on recorded
casts or land events. T4 is access by turn 4. Fetch targets can be recorded
as played while the fetch itself is not. The commander is not drawn. Technical
incompletes are excluded. Samples overlap and are selected by game state.
Comparisons across brackets reflect different opposition. With 96 cards,
chance outliers are expected.

## First checks

1. Skullclamp, Professional Face-Breaker, Yawgmoth and Warren Soultrader.
   Check use of sacrifice outlets, eligible equip targets, life thresholds and
   impulse-draw timing. The current pilot restricts several activations.
2. Adeline, Anim Pakal, Caesar and Redoubled Stormsinger. Check attack choices
   and token entry timing. Valuable attackers outside the explicit payoff list
   receive reduced attack willingness.
3. Deflecting Swat, Flawless Maneuver, Clever Concealment and Teferi's Protection.
   Check legal response opportunities and actual uses. The protection handler
   uses a threatened-value threshold and limited modes.
4. Firebender Ascension, Delney and Windcrag Siege. Record qualifying triggers,
   copies and mode choices. Their payoff depends on sequencing and board state.

These checks would require targeted decision traces or controlled scenarios.
No new simulations or changes to the engine, opponents, deck or pilot were made.
