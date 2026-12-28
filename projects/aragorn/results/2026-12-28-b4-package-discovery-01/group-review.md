# Aragorn B4 — specific package review

## Scope

The original discovery model was fitted on all 5,000 collected games
(4,994 valid). The 2,000/3,000 split was a separate check of stability and
prediction. The follow-up below reanalyses the existing logs. No games or
deck changes were added.

## Specific three-card contexts

For a focal spell A, compare its first cast with neither, one or both of
two permanents already present. A residual is the win outcome minus a
prediction based on card, timing and general board counts. The contrast
is residual(11) − residual(10) − residual(01) + residual(00).
It measures a conditional association. It does not identify a causal
three-card effect or the value of adding a card to a deck.

The full-sample analysis uses five game-level folds for out-of-fold
predictions. A separate check uses the first 2,000 games for discovery and
the next 3,000 for validation. The search examines 8,433 supported
directional contexts, requiring at least 25 games in each of the four
cells in the full sample. The split check requires 15 in each cell of a
batch. Thousands of comparisons remain a major source of false positives.

### Candidate contexts

All win counts below refer to the outcome of the game containing the first
cast. The two board cards are present immediately before that cast.
The contrast is in percentage points after subtracting the model's
predictions. Cell order is neither, first only, second only, both.

| Cast | Board cards | Neither | First only | Second only | Both | Contrast, first 2k / next 3k |
|---|---|---:|---:|---:|---:|---:|
| Fyndhorn Elves | Aragorn / Elvish Mystic | 136/625 | 135/251 | 3/45 | 48/62 | +31.6 / +19.2 |
| Ranger-Captain of Eos | Intruder Alarm / Samut | 175/499 | 36/86 | 46/85 | 30/31 | +38.1 / +10.6 |
| Jetmir | Aragorn / Inga and Esika | 131/467 | 376/438 | 17/33 | 141/168 | −40.1 / −14.1 |
| Esper Sentinel | Mother of Runes / Ranger-Captain | 272/880 | 27/35 | 143/333 | 20/46 | −43.6 / −27.4 |
| Aragorn | Delighted Halfling / Fyndhorn Elves | 865/3,481 | 128/510 | 110/422 | 5/52 | −27.6 / −13.6 |

Fyndhorn/Aragorn/Elvish Mystic is a candidate for a sequencing review.
The two green spells can interact with Aragorn's green cast trigger.
The small second-only cell makes the contrast unstable. Check whether
mana development and the timing of the commander explain the pattern.

Ranger-Captain/Alarm/Samut is a high-win context with only 31 both-present
games. The positive contrast shrinks in the extension. Examine actual
untaps and spell sequencing before treating it as a package.

Jetmir with Aragorn and Inga has a high raw win rate in the both-present
cell. Aragorn alone already has a high rate in this comparison. The
negative contrast does not mean that Inga makes Jetmir worse. It shows
why a strong board and an extra interaction are different questions.

The Esper and commander/dork negative contrasts are hypotheses about
context. They do not justify cutting protection or mana creatures.
Protection cards may be held for difficult games and dorks may appear
in earlier turns. The both-present cells are small.

### How stable are these findings?

Of the 20 largest discovery contrasts, 17 met the extension support
threshold and 11 retained their sign. This is exploratory evidence,
not a confirmation rate. Selection among thousands of contexts and
unmeasured board differences can produce large contrasts. The full-sample
ranking also uses the extension and cannot be independently validated
by that same extension.

## Turn 10

The stored games do not record the winner at turn 10 or a game-end turn.
Filtering cast observations through turn 10 is possible. Stopping games
at turn 10 would create unresolved outcomes and requires a defined
censoring rule or a separately validated outcome measure.

The filter retains 52,128 of 53,822 first-cast observations, removing 3.1%.
Only 339 of 4,994 valid games had any first cast after turn 10. Those games
won 186 times, illustrating that late observations come from a selected
set of games.

| Analysis | Supported contexts | Discovery top 20 with extension support | Same sign |
|---|---:|---:|---:|
| All turns | 8,433 | 17 | 11 |
| Through turn 10 | 6,274 | 15 | 12 |

The candidate sets differ, and the latter result does not demonstrate
better generalisation. Use all turns as the default and turn 10 as a
sensitivity view. A hard game cutoff would change the question being asked.

## Make the feature usable

1. Show the focal spell, the two or more board cards and all four cell
   counts and win rates. Display the direction of casting separately.
2. Show raw and adjusted contrasts, discovery/extension estimates,
   uncertainties, and the number of supported cells. Mark low-support
   and unstable results as unknown.
3. Rank a small set of candidate groups using both support and stability.
   Let the user inspect the actual cast contexts and the underlying cards.
4. Display high-performing combinations separately from positive
   interaction contrasts. A group can win often without an extra
   interaction beyond its members.
5. Use the findings to choose a few concrete questions. Check sequencing
   and mechanics in the logs before selecting any swap. Test a specific
   replacement only if its decision value warrants the cost.

The raw event log lacks ability attribution, mana availability and exact
exit times. A future targeted collector could record untap and mana
sources, commander triggers and token creation. These additions would
help explain a candidate. They cannot establish the effect of a swap
without an intervention.

## Reproduction

Run `python3 tools/package_group_diagnostics.py <run>` in a fresh copy
of the analysis directory. The script reads the existing shards and
writes `analysis/triple_diagnostics.json`. It does not simulate games.
The output contains cell counts, contrasts, standard errors and ranked
candidate contexts for all turns and through turn 10.
