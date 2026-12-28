# Aragorn B4 Package Discovery — detailed review

## Decision

Keep the current deck unchanged on the strength of this analysis. The sample
supports a broad board-development signal and a few hypotheses worth checking.
It does not establish a reliable ranking of specific packages or the effect of
any sideboard replacement. Stop collection at 5,000 games as requested.

The most useful next change is to the analysis. Evaluate the general board
model first and require independent evidence of improvement before using
specific interaction scores to recommend swaps.

## Sample and scope

The unchanged Aragorn list played 5,000 B4 games. There were 1,117 wins,
3,877 losses and 6 technical limits. Valid WR was 22.37%. Four valid games
had no recorded spell cast. The model used 53,822 first-cast observations
from the remaining 4,990 games. The first 2,000 games and the additional
3,000 use distinct seeds and the same collection model.

The collector records the pilot's non-token permanent presence at cast
boundaries after costs, alongside spell turn, spell number, creature count,
creature power and land count. It stores changes between boundaries.
Transitions between casts can be missed. Tokens contribute to creature
counts and power, but their identities are not tracked. Opponent boards and
individual ability contributions are unavailable. The data describe this
heuristic pilot and opponent model.

## What the data support

### General board development is informative

The following are raw win rates in games where the card was first cast with
the indicated number of creatures already present. They describe the
conditions of casting, not the benefit caused by casting the card.

| Card | 0–2 creatures | 3–5 creatures | 6+ creatures |
|---|---:|---:|---:|
| Jetmir | 21.8% (66/303) | 36.2% (79/218) | 88.9% (520/585) |
| Overwhelming Stampede | No observations | 32.1% (87/271) | 76.8% (202/263) |
| Beast Whisperer | 20.7% (84/405) | 32.4% (79/244) | 67.5% (183/271) |
| Green Sun's Zenith | 21.5% (112/521) | 32.8% (61/186) | 74.3% (156/210) |

The pilot tends to cast several spells on developed boards, and developed
boards are associated with winning. Jetmir and Stampede are consistent with
a combat-finisher package. The same trend for tutors shows why it cannot
be attributed entirely to the finisher's text. The model also includes
creature power, so a creature-count coefficient holding power constant
answers a narrower question than the raw table.

A diagnostic trained on the first 2,000 games and evaluated on the extra
3,000 compared four models. Lower log loss and Brier score are better.

| Model | Held-out log loss | Brier |
|---|---:|---:|
| Cast card and timing | 0.4594 | 0.1442 |
| Add general board counts and card-specific count terms | 0.4294 | 0.1320 |
| Add permanent identities | 0.4383 | 0.1358 |
| Add card-by-permanent interactions | 0.4598 | 0.1436 |

Adding general board information improved game-average log loss by 0.0300
with a conditional bootstrap interval of 0.0254–0.0344. Adding identities
then worsened it by 0.0089. Adding specific interaction features worsened it
by a further 0.0215. These are post-hoc checks on the existing extension.
The intervals resample games and condition on the fitted models. They do
not include model-selection uncertainty. A 2,993-game evaluation set
contained at least one cast. The model is not a forecast at game start.

### Specific hypotheses

These are descriptive first-cast comparisons. “Present” means the named
permanent was already observed on the board at that cast. The reverse order
is a different comparison.

| Cast | Permanent present | Present WR | Absent WR |
|---|---|---:|---:|
| Jetmir | Aragorn | 85.3% (517/606) | 29.6% (148/500) |
| Archivist of Oghma | Kinnan | 65.4% (53/81) | 32.3% (219/678) |
| Intruder Alarm | Selvala | 60.0% (51/85) | 34.1% (250/734) |
| Bloom Tender | Intruder Alarm | 66.7% (52/78) | 33.5% (318/949) |
| Beast Whisperer | Chulane | 79.5% (35/44) | 35.5% (311/876) |
| Overwhelming Stampede | Fyndhorn Elves | 49.4% (43/87) | 55.0% (246/447) |

**Jetmir and Aragorn** are the clearest candidate to investigate. Aragorn can
create tokens from white spells, including casting Jetmir, and Jetmir rewards
a wide board. In the reverse order, Aragorn cast with Jetmir present won
49/111 games (44.1%), versus 1,059/4,354 (24.3%) without Jetmir. The
reverse comparison has a much smaller present sample. The directed
regularised coefficient for Jetmir with Aragorn was +0.78 in the first
batch and +0.60 in the extension. These are log-odds model coefficients,
not percentage-point gains.

As a sensitivity check, compare within nine possible bands of creature
count (0–2, 3–5, 6+) and turn (1–4, 5–7, 8+). Retaining bands with at least
five observations per condition and weighting by overlap reduced Jetmir's
raw 55.7-point gap to 21.0 points. This is still a descriptive difference.
The check does not adjust for power, mana, opponents or all other cards.

**Archivist and Kinnan** showed a positive coefficient in both batches
(+0.35, +0.71). Kinnan's mana ability and Archivist's opponent-search
trigger do not establish a direct interaction. Treat the association as a
possible proxy for other game conditions until the engine can show the
underlying events.

**Intruder Alarm and Selvala** had a high raw present WR but the fitted
coefficient changed sign (+0.23 in one random half, −0.22 in the other).
The independent-batch coefficient was −0.17 then +0.23. Their mechanics
justify curiosity about untapping, but the present data do not demonstrate
a reliable advantage. The same caution applies to Bloom and Alarm.

**Stampede and Fyndhorn Elves** had negative directed coefficients in
both batches (−0.77, −0.34). The elf can provide mana and a body.
The result does not justify cutting it. Casting a finisher on a board
containing a small mana creature can differ from casting it on a board
with larger threats. The coarse stratified difference was −10.6 points
and remains vulnerable to unmeasured board quality and selection.

## What cannot be concluded

- The 208 groups are overlapping, greedily generated positive cliques of
  three to five cards. They are candidates, not 208 validated packages.
  Only 137 appeared in at least 20 cast contexts. The highest-scoring
  Archivist/Kinnan/Llanowar group appeared in 38 games, winning 30.
  The split was 15/17 then 15/21, and selection used the full sample.
- Of 4,121 directed relationships eligible in both independent batches,
  2,004 retained their sign. Among the 20 strongest initial relationships,
  only 9 retained their sign. A sign match alone is not significance.
  The 552 negative network edges do not establish 552 harmful combinations.
- A high joint WR may reflect survival, developed boards, or pilot choices.
  An absent permanent at cast may never have been drawn, may have left,
  or may have been deliberately held. These cases cannot be separated
  completely from the current log.
- The model cannot tell how much damage, mana, life or cards a permanent
  contributed. It cannot distinguish a useful ability from a useful body.
  It cannot establish whether a different deck list would win more games.
- No testboard card was played. The sample cannot rank sideboard additions,
  infer the effect of cutting a card, or establish B3 behaviour.
- Exit timing is observed at the next cast. Token identities, opponent
  permanents and brief transitions between casts are missing. The engine
  models opponents heuristically, so results need not generalise to real pods.

## What should change

### 1. Change analysis before changing the deck

Keep the general-board model as the reference. Evaluate additional identity
and interaction terms against independent games with game-level splits.
Tune regularisation using training games only. Report uncertainty and
support for each direction, and mark unvalidated edges as unknown.
Consider a simpler model with fewer card-specific terms before building
large networks. Expected outcome is fewer attractive-looking but unstable
groups. The existing diagnostic suggests better predictive performance,
with no guarantee of improved causal identification.

### 2. Improve context selectively

Record compact counts of tapped/available mana, creature power distribution,
commander presence, and the source of tokens. For targeted investigations,
add actual mana production, untaps, commander triggers and relevant
removal events. Separate card access, decision to cast, resolution and
ability use. Start with the current logs wherever possible. A richer log
can explain mechanisms and separate cases better, but cannot itself prove
that a swap improves deck WR. Any new simulation requires approval.

### 3. Preserve the deck while forming targeted hypotheses

Keep Jetmir, Aragorn and early mana creatures in the working list. The
data favour maintaining board development and offer no sound basis for
cutting mana elves. Check whether Jetmir is useful with a board already
developed, including cases where Aragorn is absent. Investigate untap
sequences before deciding whether Intruder Alarm and Selvala form a
reliable package. Expected outcome is a narrower shortlist, not a measured
deck WR increase.

Possible sideboard experiments, based on card function rather than results
for the unplayed cards

- **Finale of Devastation for Overwhelming Stampede** would add a flexible
  creature search. At X ≥ 10 Finale can finish a game, at a much higher
  mana requirement. Expect more early utility and fewer inexpensive
  large-board finishing opportunities. The net WR direction is unknown.
- **Loran of the Third Path** is an option if immediate artifact or
  enchantment removal becomes more important. The sample does not identify
  a cut for it. Replacing Aura Shards would lose repeatable removal, and
  the earlier Jeska's Will decision should be checked before revisiting
  that slot. I would leave this candidate untested for now.
  
These are hypotheses only. No swap has been tested or approved here.

## Cost and next decision

The current testboard has 15 cards and the mainboard 99. A full 1-for-1
matrix has 1,485 variants. At 300 games each it costs 445,500 games before
baseline. Land-neutral screening leaves at most 945 variants or 283,500
games. A 3-by-3 shortlist costs at most 2,700 games at the same cap, plus
a matched baseline. Some combinations may be ineligible.

At a 22% WR, 300 independent games give a rough 95% margin of ±4.7 points
for one rate. Two independent rates give roughly ±6.6 points for their
difference. Matched seeds can change that uncertainty. Small differences
will often remain unresolved. Prioritise a few functional replacements,
keep land count fixed, and test a combined swap only when the individual
results and mechanics justify it. Do not interpret multiple simultaneous
changes as isolated card effects.

## Reproduction

The collection manifest and two compressed shards are in this run folder.
The analysis folder contains the complete directed scores, group support,
cross-group links, independent replication and diagnostics. The diagnostics
use the stored games only. Run `python3 tools/package_diagnostics.py <run>`
and `python3 tools/package_stratification.py <run>` in a fresh copy of
the analysis output if reproducing the calculations. The first command
writes a new diagnostics file and refuses to overwrite it.
