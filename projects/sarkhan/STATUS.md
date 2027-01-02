# Sarkhan B3 – validation status

Baseline unchanged, 100 cards / 91 distinct Oracle records.
The existing Lab B3 table is used. Shared core and opponent policies were not modified.

## Current implementation

- Deck pilot, mana, spell actions, combat and entry triggers, token replacements,
  copying, utility lands, tutor paths and reporting are implemented in the project.
- 64 deterministic tests passed locally. The per-card review index is in
  card_review.csv. A path test covers only its named scenario.
- Twelve-game diagnostic runs exercised the B3 loop. Results are diagnostic only.
- Ganax with Draconic Visitor mandatory-loop and damage-payoff cases are tested.
- Report events distinguish natural/fetch, tutor-to-hand, tutor-to-board and cast.

## Remaining validation

Full N300 approval has NOT been granted. The abstract B3 opponents do not contain
printed card identities and mana values. The project uses action-cost-derived
model values for Steel Hellkite. Battle attacks are conservatively diverted only
when the abstract defender has no eligible blocker. Astral Dragon selects own
noncreature permanents. These are explicit model limitations.

Review remaining card-specific timing and target scopes, simultaneous triggers,
combat and mana interactions against Oracle. The card review index is not a
full approval registry. Register only passing executable evidence and document
the model assumptions before deciding whether the pilot is valid for N300.

## Commands

    python -m unittest discover -s projects/sarkhan/tests -q
    python -m projects.sarkhan.run_b3 --diagnostic --games 12 --out /tmp/sarkhan_diag.jsonl
    python -m projects.sarkhan.preflight

The statistical runner remains blocked by preflight. No N300 games were run.
Read docs/REPORTING.md before producing a report.

## Cyclonic Rift pilot policy

Single-target use is limited to a live combo attempt, lethal combat or a high-impact permanent. Otherwise the pilot holds Rift and reserves overload mana when the opposing board warrants a reset. It overloads before combat to prevent projected lethal or at the end of an opponent turn when the modeled board value reaches 8. Low-impact rocks alone do not trigger overload. The board score is a heuristic. Mana payment includes filtered sources such as Izzet Signet. Focused tests are in tests/test_cyclonic_rift.py. No statistical results were recalculated for this change.

## Pilot decisions: resource development and combat

Fiery Islet is retained during early development and cycled after combat with surplus lands. Mystic Remora upkeep weighs development and recent opposing spell activity; age counters belong to each permanent. Shadowspear is equipped after development and may move to a substantially better attacker. Frostcliff Siege chooses Temur for immediate combat development or Jeskai for likely combat-damage card draw; Jeskai triggers once per damaged player per damage step. These are heuristics. See tests/test_pilot_decisions.py. 109 deterministic tests and 12 game-path diagnostics completed. No statistical cohort was run.

## B3 testboard and Remora policy, 2027-01-02

The 24 testboard cards are recorded in testboard_oracle.json and handled by
testboard_pilot.py. The 124 deterministic tests passed. The bounded screen
and three finalist arms are documented in results/b3-testboard-20270102.
The separate Remora policy comparison is in results/remora-policy-b3-20270102.
The baseline and shared Lab code remain unchanged. The opponent-land proxy,
target selection and timing limitations are described in the report analysis.
The local pilot gained a lifelink handler and multi-face mana-cost correction.

## Adaptive sideboard exploration, 2027-01-02

All 24 sideboard cards reached at least 100 Drawn and 40 T4 observations
in the B3 land-protected multi-swap exploration. The run used 2,532 attempts,
including 18 round limits and one technical abort. The corrected loyalty
initialization is covered by the deterministic suite. See
results/b3-adaptive-20270102 for the run state, composition, report and
selection. No changes were made to the confirmed baseline.

## Submitted list and testboard, 2027-01-02

The corrected submitted list in baseline.txt contains 99 main-deck cards
and one Sarkhan, Soul Aflame. Dragonspeaker Shaman and Terror of Mount
Velus were erroneously retained in the earlier import and are on the testboard.
Sarkhan, Dragon Ascendant is a distinct card, not a second commander.

Promoted: Firkraag, Mana Drain, Marang River Regent, Roiling Dragonstorm,
Seize the Spoils and Shimmer Dragon. Moved to the testboard: Invasion of
Tarkir, Jeska's Will, Shadowspear and The Fire Crystal. Swan Song was added
to the testboard. The selected testboard is testboard.txt; the older
testboard_oracle.json remains an implementation cache for historical runs.

Current card evidence is in current_validation.json and
current_rules_registry.json. The B3 opponent model exposes abstract actions,
so Mana Drain's mana value and Swan Song's spell type use modeled action
information where printed cards are unavailable. These are approximations.
The focused rules tests and full deterministic suite passed. No statistical
games were run for this update.

## B3 current list N300, 2027-01-02

The corrected 99 + 1 list passed preflight and 154 deterministic tests.
The Terror of the Peaks trigger was corrected for non-Dragon creatures before
12 diagnostic games and the N300 statistical run. The latter completed with
116 wins, 181 losses and 3 draws. See results/b3-current-n300-20270102/report.
The abstract opponent and trigger-order limitations remain documented there.

## Goldspan sequencing

With untransformed Sarkhan in play, prioritise Goldspan before other Dragons
when a combat is available. The copy decision values the two potential attack
Treasures. After combat the pilot can cast Dragons using Goldspan's actual
Treasure income. Sarkhan's discount is absent while copied. This is a heuristic
and does not guarantee both attackers survive or can attack.

Focused tests: `test_goldspan_sequencing` (cost, copy, attack income, second
main and restoration). No new statistical cohort was run for this change.

## Rückkehr-Swaps B3, 2027-01-02

Vandalblast, Ruby Medallion und Jeska's Will bleiben für künftige Tests vorgemerkt
(siehe future_tests.json). Gemeinsam mit den fünf höchsten Drawn-WR-Kandidaten
aus dem Goldspan-Swap-Pool wurden 14 zulässige OUT-Slots geprüft. Die
Referenz war die finale N1000-Liste. 112 Paare erhielten N30, vier davon wurden
auf N300 erweitert. Insgesamt 4’740 Versuche, 4’737 gültig, drei Rundenlimits.
Die besten explorativen Ergebnisse waren Dragonspeaker Shaman und Vandalblast
jeweils für Dragon Tempest. Die Auswahl und Erweiterung teilen Seeds und Daten.
Keine Hauptlistenänderung. Details stehen in results/b3-return-swaps-20270102.
