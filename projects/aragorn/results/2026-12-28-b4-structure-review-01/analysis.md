# Aragorn B4 — deck structure and mana-package review

## Main conclusions

Keep the current mana package as the reference. The strongest actionable question is whether Intruder Alarm earns its slot independently of mana generation. Test removing only Alarm first, followed by the cheap-only and efficient-mana alternatives. No mana-package variants were simulated in this review. The separate Thalia tax diagnostic was run on 300 paired seeds per condition.

The commander is a major marker of successful games. Later creature casts are more multicoloured, so a blanket claim that late creatures lose their commander value is unsupported. Esper Sentinel has a negative adjusted timing association; Queen of Dale does not show a clear one.

## How the deck is built

The 99 plus commander contain 46 front-face creatures including Aragorn and Witch Enchanter, 34 front-face lands and 20 other noncreature nonlands. Witch Enchanter and Sink into Stupor provide two additional land options. These counts describe card faces, not land drops. Roles overlap.

Aragorn rewards casting white, blue, red and green spells, once per colour on each spell. This makes early development, access to all four colours and repeated casts central. Cheap creatures can supply mana, trigger Aragorn later and contribute to combat. The deck also contains draw engines, interaction, stax, tutors and finishers. Their usefulness depends on sequencing and whether the commander survives.

Seven one-mana mana creatures form the cheap group. Bloom Tender, Heronblade Elite and Selvala are the scaling group. Inga and Esika grants a mana ability to creatures, and Enduring Vitality does likewise. Kinnan amplifies nonland mana. These support cards should be considered separately from self-contained dorks. Arcane Signet, Sol Ring and Gaea's Cradle provide other acceleration.

The likely tension is spending early turns on mana while delaying cards or interaction. An early dork can enable a strong turn-three commander or leave mana open, but excess mana after development can be redundant. Alarm lets creatures untap when any creature enters, including opponents' creatures. It also stops normal creature untaps. It can enable repeated nonmana activations and benefits from opposing creature entries, so its value need not come entirely from ramp. The simulator does not attribute each activation's contribution to a win.

## Commander absence and colour

| Game condition | Wins / games | Win rate |
|---|---:|---:|
| Aragorn ever cast | 1108 / 4465 | 24.8% |
| Aragorn never cast | 9 / 529 | 1.7% |

This is a large descriptive gap. Games can end before Aragorn can be cast, and mana problems or removal affect the opportunity to cast him. It does not estimate the win rate if Aragorn were forcibly withheld. The recorded cast need not resolve.

| Creature cast window | Multicolour casts | Share | Mean colours |
|---|---:|---:|---:|
| T1–3 | 1408 / 10463 | 13.5% | 1.145 |
| T4–6 | 3644 / 13478 | 27.0% | 1.328 |
| T7+ | 3584 / 12431 | 28.8% | 1.360 |

Commander excluded. These are colours of the creature card, not the colours it produces. Later casts have more colours on average. With Aragorn present, a multicoloured creature can generate multiple triggers. Compare spells at similar turns and commander presence before attributing timing differences to card weakness.

## Queen and Esper

| Card | T1–3 wins / games | T4–6 | T7+ | Adjusted late minus early |
|---|---:|---:|---:|---:|
| Esper Sentinel | 137 / 521 | 134 / 417 | 191 / 356 | −8.4 pp (−14.1 to −2.7) |
| The Queen of Dale | 93 / 353 | 92 / 341 | 166 / 258 | −1.2 pp (−7.9 to +5.4) |

The raw win rates rise late because only surviving games reach late turns. After adjustment, Sentinel's late casting is less favourable in this model. An early Sentinel has more chances to draw cards and opponents may pay less easily early. These are plausible mechanisms, not measured card draws. Queen's interval includes substantial differences in either direction. Her two colours can trigger Aragorn twice, and her mana ability for legendary spells and combat role can still matter late. No general late-creature cut follows.

## Strongest observed scenarios by group

For each group we searched ten predefined contexts and selected the largest adjusted residual difference with at least 100 distinct games on each side. Positive values mean the group was cast in a context with a higher outcome residual than in its comparison context. They are exploratory, overlapping and selected after examining multiple contexts. A card can contribute in several groups and games. Intervals do not correct for selection or establish causal effects. Draw permanent means a tagged permanent on the board at cast time, not that it actually drew a card.

| Group | Strongest observed context | Residual difference, 95% interval | Games in context / comparison |
|---|---|---:|---:|
| ramp | Intruder Alarm on board | +4.9 pp (+1.2 to +8.6) | 494 / 4703 |
| mana creature | Intruder Alarm on board | +5.8 pp (+1.9 to +9.7) | 403 / 4312 |
| cheap mana | Intruder Alarm on board | +6.8 pp (+2.6 to +11.0) | 333 / 3703 |
| scaled mana | Intruder Alarm on board | +3.8 pp (-1.8 to +9.4) | 194 / 2235 |
| draw | cast turn 1-3 | +3.6 pp (+1.4 to +5.8) | 1699 / 3683 |
| tutor | draw permanent on board | +5.1 pp (+2.2 to +8.1) | 1351 / 1581 |
| interaction | draw permanent on board | +4.7 pp (+2.5 to +6.9) | 2403 / 3101 |
| counter | draw permanent on board | +6.3 pp (+2.2 to +10.4) | 843 / 835 |
| stax | draw permanent on board | +5.7 pp (+3.2 to +8.1) | 1787 / 2468 |
| combat | draw permanent on board | +5.2 pp (+3.3 to +7.1) | 2655 / 4007 |
| finisher | commander on board | +12.2 pp (+8.8 to +15.5) | 1186 / 958 |
| engine | scaled mana creature on board | +6.0 pp (+3.1 to +8.9) | 1259 / 3963 |
| commander | scaled mana creature on board | +7.2 pp (+3.9 to +10.5) | 901 / 3564 |
| intruder | scaled mana creature on board | +8.9 pp (+2.2 to +15.5) | 203 / 616 |

The repeated draw-permanent result is one shared context across several groups. It should not be counted as independent evidence for each group. The finisher/commander result is largely expected and has little deckbuilding value by itself. The scaled-mana/Alarm and scaled-mana/commander contexts deserve closer attention because they suggest a specific sequencing question.

## Sequencing and what might be misleading

When Aragorn was cast with a cheap mana creature already on board, the adjusted residual difference was about −2.6 pp. When a cheap mana creature had been cast earlier, the difference was −4.1 pp. These are different conditions. A prior cast may have been countered or the creature removed. The simulator snapshots the board at the next cast and does not count tokens in these role conditions.

A draw spell following an earlier cheap dork showed −5.5 pp (−8.4 to −2.7). An engine following an earlier cheap dork showed −4.5 pp (−7.2 to −1.8). An engine with a scaling mana creature present showed +6.0 pp (+3.1 to +8.9). The scaled creature may be a consequence of having resources and surviving long enough. None of these values proves the dork caused the subsequent result.

For a useful follow-up, record first mana source cast, first commander cast, available and spent mana by turn, commander triggers by colour, dork removals and unused mana. Compare curves at fixed turns, including games that end before the checkpoint separately. Track each Alarm untap, what was tapped before it, whether mana was spent, and nonmana abilities activated. This distinguishes a mana engine from protection, tutoring, token production and incidental opposing creatures. Do not infer an extra mana from an untap alone.

## Hypotheses ranked by deckbuilding implication

### 1. Alarm may be useful mainly for nonmana actions

The implication is a possible slot replacement without dismantling acceleration. The +8.9 pp association for scaling mana with Alarm is suggestive but rests on only 203 context games and 616 comparison games. It can reflect strong boards and opponent creature entries. Alarm also untaps utility creatures such as Captain Sisay and Mother of Runes. An unconfirmed hypothesis is that these activations, or repeated Aragorn tokens, explain more of the association than mana. Another is that Alarm merely identifies games already going well. First compare removing only Alarm with the unchanged list, then instrument actual uses.

### 2. Early mana may crowd out card access or interaction

The negative associations after cheap dorks could indicate too many mana sources or an AI that deploys them at the wrong time. They could equally arise because draw spells are cast as recovery after an early dork is killed. Test a cheap-only package and a cheap-plus-efficient-scaling package against the unchanged list, preserving land count and other slots. Track commander timing, cards seen and mana unused. A slower commander or worse recovery would argue against a cut even if mana utilisation rises.

### 3. Scaling mana may be valuable only in specific boards

Bloom Tender scales with colours among permanents, Heronblade Elite with power and Selvala with the greatest power. The strongest observed commander context with scaling mana was +7.2 pp (+3.9 to +10.5). This can be a healthy board rather than acceleration. A more specific hypothesis is that mana generated after Aragorn enters enables a second multicolour spell and protection in the same turn. Record mana generated and spent before and after commander entry. The alternative is that these cards are expensive redundant mana once the deck is established.

### 4. Reconnaissance may convert combat into usable mana

Reconnaissance can untap an attacking creature and remove it from combat. An eligible dork can attack and be removed from combat before damage, then tap for mana. It can also be untapped during the end of combat step for postcombat mana use. A creature already tapped for mana cannot attack without first being untapped, and a summoning-sick creature cannot attack without haste. Removing a creature after combat damage does not undo that damage. Vigilance can avoid tapping to attack. This option adds a card and competes for a slot; its protection utility and extra mana should be measured separately. It is untested here.

### 5. Later multicolour creatures may be better finishers of the turn

Later casts are more multicoloured in this sample. Queen can also help cast legendary spells. The unconfirmed hypothesis is that late multicolour spells are particularly valuable when Aragorn is already present, while Sentinel has fewer remaining turns to draw cards. Count actual commander triggers, cards drawn by Sentinel and mana spent through Queen. Timing and selection may explain the apparent difference.

## Proposed mana-package experiments

These are future tests, with the unchanged list as the common reference. No results are claimed for these variants.

| Priority | Variant | Question |
|---|---|---|
| 1 | Remove only Intruder Alarm | Does Alarm justify a slot independently of the dorks? |
| 2 | Keep cheap dorks and efficient scaling dorks | Do expensive enablers add value beyond efficient mana creatures? |
| 3 | Keep only early cheap dorks | Does reducing late ramp improve card access without delaying Aragorn? |
| 4 | Remove tap-for-mana creature package and Alarm | Can noncreature ramp and lands support the deck? Define whether granted mana abilities and Kinnan are also removed. |
| Reference | Keep everything | Establish the common baseline. |
| 5 | Add Reconnaissance to the existing package | Does combat untapping create usable mana or protection often enough? |

Define the exact outgoing cards and replacement slots before running. Keep land count, opponent mix and seed schedule fixed. Compare one package at a time against the same baseline, with no automatic additional swaps. The cheap-plus-efficient variant may already contain the main cheap and scaling dorks, so it requires an explicit list of the additional enablers to remove. A no-dork variant may require revisiting Kinnan and granted abilities. Keep that decision visible.

## Thalia diagnostic

A 2×2 paired experiment retained Thalia's body in all arms and independently enabled its tax on our spells and on opponents' spells. This isolates the modelled tax effects. It does not compare a legal deck with and without Thalia.

| Own tax | Opponent tax | Wins / games | Win rate |
|---|---|---:|---:|
| Off | Off | 68 / 300 | 22.67% |
| On | Off | 68 / 300 | 22.67% |
| Off | On | 69 / 300 | 23.00% |
| On | On | 68 / 300 | 22.67% |

Across paired seeds, the average self-tax contrast was −0.17 pp (bootstrap 95% interval −0.50 to 0.00), and the opponent-tax contrast +0.17 pp (−0.50 to +1.00). Both taxes versus neither was 0.00 pp (−1.00 to +1.00). These narrow empirical intervals reflect very few changed win outcomes in this specific simulator. They cannot establish equivalence in real games or account for rare events absent from the sample.

With both taxes active, the model logged 53 own noncreature casts with Thalia present, including 3 commander-enabled free-spell casts, 60 opponent answer-tax payments, 17 combo-tax payments and 4 combo delays attributed to tax. These are event counts, not distinct games. They do not count spells never attempted or every opportunity lost. The diagnostic corrects handling of Fierce Guardianship and Flawless Maneuver alternate costs and named opponent answers in taxed arms. The opponent policy is heuristic and does not fully simulate all strategic responses. The previous suggestion to cut Thalia on the basis of the pilot was too strong. Keep her in the reference and test a legal replacement separately if a slot decision is needed.

## Method and limits

The source is the full existing B4 sample of 5,000 games, with 4,994 valid outcomes and six technical limits excluded. No new games were run for the structure analysis. Each card's first cast per game is used. Contexts are evaluated at cast time. Cards and groups overlap. A five-fold game-level out-of-fold logistic model adjusts for card, turn, spell number, lands and board creature count and power. Residual contrasts are differences in observed outcome minus predicted outcome. Intervals cluster by game. Adjustment does not remove unobserved decisions or survival bias. Scenario selection and multiple comparisons make the strongest values optimistic.

The Thalia experiment used 300 paired seeds per arm, 1,200 completed games total, with the same B4 opponent schedule. The simulator uses a diagnostic rules override and leaves the actual deck unchanged. No other package variants were run. The raw game records and scripts are in the repository.

## Data

[Group scenarios](group_scenarios.csv) · [Card timing](card_timing.csv) · [Timing contrasts](timing_contrasts.csv) · [Creature colours](creature_colours.csv) · [Commander games](commander_games.json) · [Thalia summary](thalia_summary.json)
