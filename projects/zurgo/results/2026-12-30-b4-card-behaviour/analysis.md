# Zurgo · B4 card behaviour, 36 lands

## Result

300 attempts, 299 valid games, 58 wins and 241 losses. One round-limit game
is excluded. The 19.4% deck WR is descriptive. The frozen deck is the
36-land sequential reference in
[the list](../../experiments/b4-36-sequential/list.json). Seeds start at
5100000000, seats rotate 0–3, and the round limit is 30. No deck or pilot
policy was changed for this study.

| Card | Previous Played WR (N) | New Played WR (wins/N) | Observed behaviour |
|---|---:|---:|---|
| Pitiless Plunderer | 19.6% (46) | 32.1% (9/28) | 128 trigger resolutions, 154 Treasures attributed across 23 trigger games. The ability is functioning in observed lines. |
| Isshin, Two Heavens as One | 23.7% (76) | 28.6% (8/28) | 77 attack-multiplier evaluations. These are evaluations, not 77 independently verified extra triggers. Zurgo accounted for 45. |
| Deflecting Swat | 19.4% (31) | 35.7% (5/14) | 14 casts and 14 observed redirects. The earlier low Played WR did not repeat in this small sample. |
| Untimely Malfunction | 27.5% (40) | 37.1% (13/35) | 32 casts for can't-block and 3 redirects. In 13 of the 32 can't-block casts, neither target belonged to a defending seat. |
| Yawgmoth, Thran Physician | 23.6% (55) | 24.0% (12/50) | 39 sacrifice costs and 39 cards drawn through the ability in 26 games. One proliferate was observed. |
| Sephiroth | 22.2% (81) | 33.3% (12/36) | 43 front-face sacrifice draws, 17 back-face sacrifice costs and 10 transformations. |
| Mardu Siegebreaker | 42.9% (42) | 37.0% (10/27) | 24 links, 87 copies created and 50 surviving immediately after the copy operation. Two links pointed outside exile. |

The previous values are from the earlier 500-game report. The new values
are conditional on actual casts, including countered spells. These are
different seed cohorts and small samples, particularly for response spells.
Neither table measures the causal effect of a card. The logger records access
including non-draw sources, so access is not labelled Drawn WR.

## Findings

**Mardu: high-priority implementation defect.** In seeds 5100000168 and
5100000222 the pilot linked Zurgo while the zone ledger placed the commander
in the command zone. The linked snapshot could still produce copies. When
Mardu leaves, the return path can put Zurgo on the battlefield even if the
commander has already been recast. A deterministic reproduction confirms the
zone inconsistency. Correct the linked-zone handling and test command-zone
choice, source departure, recasting, and legendary copies before interpreting
Mardu's results. The pilot currently selects the highest-valued non-token
creature, preferring noncommanders. It does not explicitly compare the
exiled creature's attack/entry payoff with keeping it in play.

**Untimely: target selection deserves correction.** The pilot selects up to
two high-value untapped opposing creatures before blockers without restricting
them to the attacked seats. In 13/32 can't-block casts no chosen creature
belonged to a defending seat. Even the remaining 19 are not proven to be
eligible blockers. Select relevant potential blockers and compare the
artifact-destruction and redirect modes before spending the spell.

**Swat: no evidence of a low-value card from Played WR alone.** The pilot
mostly uses it for redirects of targeted effects against own permanents with
value at least five. This omits other possible spell/ability targets and
conditions play on a threat already occurring. Observed window counts can
repeat and are not legal-use counts. Inspect response windows before changing
its policy. Five wins in 14 games is too small to rank it reliably.

**Plunderer:** the observed trigger-to-Treasure path works, including token
multipliers. The main question is opportunity frequency and whether the
Treasure changes the next play. Do not cut it from this evidence alone.

**Isshin:** the extra-trigger path is exercised, especially with Zurgo.
The multiplier hook counts evaluations and cannot establish the marginal
value of each extra trigger. Check actual effects and ordering in a focused
trace if a cut is being considered.

**Yawgmoth:** the pilot only sacrifices tokens in its routine activation and
keeps life above five. It can miss useful non-token sacrifices. Proliferate is
restricted to a high-cost discard and existing own counters. Compare this
policy with a targeted alternative before judging the card.

**Sephiroth:** the pilot usually sacrifices tokens for the front-face
draw and tokens on the transformed attack. The observed draws and transforms
show both sides are used. Its policy omits non-token sacrifice choices, which
could matter in some board states. Recheck those choices and ordering with
Isshin before testing a cut.

## Reproduce

From the repository root

```sh
python3 -m projects.zurgo.run_card_behaviour_study \
  --deck-list projects/zurgo/experiments/b4-36-sequential/list.json \
  --games 300 --workers 6 --out /tmp/zurgo-behaviour-b4
python3 -m projects.zurgo.audit_mardu_link
```

The run writes compressed detailed traces locally, a manifest, per-game
counts, summary and example records. The published files retain the
manifest, summary and per-game counts. The full trace can be regenerated.
The diagnostic run used the existing Zurgo pilot with observation hooks;
it does not independently validate all card rules or opponent abstractions.
