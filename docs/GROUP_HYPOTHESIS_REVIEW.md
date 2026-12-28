# Group Hypothesis Review

Optional analytical step for a fixed deck and bracket. Use it when understanding
the deck's plan could change a decision. It does not run games, edit the list or
replace the central swap workflow. Start with compatible existing logs.

## 1. Define groups before reviewing outcomes

Describe the deck's plan and assign a small, versioned set of functional tags
to its cards. A card may have several jobs. Record the membership and rationale;
keep ambiguous or unimplemented cards visible. Start with card type, mana value,
spell colours and jobs such as ramp, card access, interaction, stax, combat
support and finishing. Separate one-shot draw from repeatable draw where it
matters. Add subgroups only for a specific decision, such as cheap mana creatures
versus scaling mana creatures, and distinguish mana output, colour flexibility
and restrictions. Cost bands are not observed casting turns. Colour identity,
spell colours and mana production are separate attributes.

Keep the commander and a mechanically exceptional card such as Intruder Alarm
as explicit entities alongside the groups. Avoid adding tags for incidental
traits unless the hypothesis requires them. Freeze the mapping for evaluation.

## 2. Write the deck hypotheses

Before inspecting the evaluation results, record the expected plan, the
assumptions behind it and the conditions that could contradict it. For each
hypothesis write down the focal group, exposure and comparison, timing window,
expected direction, practical implication and alternative explanations.

Examples for a four-colour cast-trigger commander

- Cheap mana creatures should accelerate the commander or allow protection
  alongside it. Compare commander timing after early dork casts and after
  dorks actually entered. Track available and spent mana if instrumented.
- Repeatable card access should sustain casts after the commander resolves.
  Compare subsequent casts at similar turns and board states, with and without
  an observed draw permanent. Actual cards drawn require ability-level events.
- Scaling mana with an untap effect may enable extra activations. Compare all
  four presence conditions for each group, and record actual mana spent and
  nonmana activations if available. A high win rate with both is not evidence
  of an extra interaction by itself.

Label hypotheses written after viewing the data as retrospective. They can
guide further work, but the same data cannot independently confirm them.

## 3. Evaluate the planned comparisons

Use each card's first cast per game as the default observation. Reconstruct
observed permanents immediately before the cast, respecting event order.
Distinguish prior cast, observed entry and current presence. A countered spell
never enters. Missing transitions are unknown. The compact collector observes
cast boundaries, so between-boundary transitions may be missed. Tokens and
opponent permanents are not individually tracked. Record turn, spell number,
board counts, mana and commander presence only where available. Do not invent
ability usage from a snapshot.

Show wins and distinct games for each condition, raw rates, turn and board
coverage, and the adjusted contrast where the model is supported. Compare like
turns and board states; use card identity, timing, lands, creature count and
power as baseline controls when available. Report residual differences in
percentage points with game-clustered uncertainty. Multiple casts from a game
are not independent. Control variables can themselves be consequences of the
mechanism, so adjusted and raw results answer different questions.

For two exposures show neither, A only, B only and both. Report the interaction
contrast separately from the joint win rate. Check order and common support.
If a cell is sparse or conditions do not overlap, mark the result inconclusive.
Use fixed turn windows as sensitivity checks without truncating game outcomes.
Do not use unfinished games as losses. Report excluded limits and unknowns.

Use game-level splits for model evaluation. Compare a simple board baseline
with the proposed added features using held-out log loss or Brier score.
Report uncertainty and stability across batches where available. A dataset
already explored is not an independent confirmation set. Do not select a
large number of pairs and then call the highest scores confirmed. If fresh
validation would change a decision, propose its budget explicitly.

## 4. Review and decide

Classify each hypothesis with its evidence, scope and alternatives

| Status | Meaning | Action |
|---|---|---|
| Strong thesis | Mechanically plausible, sufficiently supported across comparable conditions and stable on independent evidence | Retain as a working deck principle for the measured setting |
| Tentative | Direction plausible but sparse, unstable or confounded | Keep as a question; improve measurement or test only if consequential |
| Contradicted | Comparable evidence consistently points against the stated prediction | Revisit pilot behaviour, assumptions and deck construction before proposing a targeted change |
| Unmeasurable | Required events or comparison conditions are missing | Record the missing evidence; avoid a card ranking |

A contradicted hypothesis is not proof that a card should be cut. First
identify whether the issue lies in the hypothesis, pilot, opponent abstraction
or deck. If a deck change is plausible, specify a legal replacement and test it
against the unchanged list with matched seeds under the normal swap workflow.
Keep exploratory findings and tested changes separate. No automatic deck edits.

## 5. Output

Keep the group registry, hypotheses and a compact decision table with expected
versus observed direction, counts, uncertainty, limitations and next action.
Highlight the few findings that add to card-level review. Routine broad board
effects and unvalidated pair rankings are secondary. Preserve the run manifest
and raw events for reproduction. Use the existing scripts as diagnostic
prototypes where appropriate; they do not yet implement an automated
hypothesis registry or a confirmation pipeline.

## Evidence from the 28 December prototype

The B4 sample had 4,994 valid games out of 5,000. General board information
improved held-out log loss from 0.4594 to 0.4294 in the package review.
Adding permanent identities and interactions worsened it to 0.4383 and 0.4598.
The functional-role model's improvement over its own baseline was 0.0007,
with an interval spanning zero. These are different model comparisons and
must not be combined into one score. The original 2k/3k split has already been
inspected.

The compact logs, basic roles, colour audit and timing checks were useful for
finding questions. Large raw pair win rates, greedy cliques and thousands of
searched interactions were unstable or explained by developed boards. The
strongest scenario per group was selected retrospectively. Retain these
outputs as historical diagnostics, not automatic deck advice. See the
[package review](../projects/aragorn/results/2026-12-28-b4-package-discovery-01/detailed-analysis.md)
and [structure review](../projects/aragorn/results/2026-12-28-b4-structure-review-01/analysis.md).

### Initial Aragorn hypotheses, not confirmed theses

| Hypothesis | Current assessment | Next decision |
|---|---|---|
| Early mana enables timely Aragorn | Tentative. Cheap dorks cast earlier correlate negatively with subsequent commander outcomes, while scaling mana on board is positive. Neither measures acceleration. | Measure first commander timing and mana spent before removing dorks. |
| Multicolour spells retain value after development | Mechanically plausible. Late creature casts are more often multicoloured. Actual trigger resolution and value are unmeasured. | Count triggers and their effects by colour and window. |
| Repeatable draw sustains the commander plan | Tentative. Draw permanents accompany favourable contexts for several roles, but these roles overlap and board development confounds them. | Track cards drawn and subsequent casts. |
| Alarm primarily creates extra mana | Unmeasurable with current events. Nonmana untaps and opposing entries are alternatives. | Compare removing only Alarm; instrument actual untaps and mana spent. |

These are retrospective examples from the reviewed sample. None meets
the independent-evidence requirement for a strong thesis. The
[Aragorn follow-up list](../projects/aragorn/reviews/b4_followup_todo_2026-12-28.md)
records proposed experiments without initiating them.
