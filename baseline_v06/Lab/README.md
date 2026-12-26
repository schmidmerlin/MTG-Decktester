# Commander Lab 0.4
Independent opponent prototypes for B3 and B4 • Python 3.10+ • standard library

Run from this extracted directory. Commands refuse to overwrite output. The included 99 + commander fixture is a synthetic test instrument. Its results have no deck-rating meaning.

```sh
python3 -m unittest -v
python3 run.py B3 --pod aggro stompy control_combo --seed 710 --games 24 --out low.jsonl
python3 run.py B4 --pod board artifacts control --seed 710 --games 24 --out high.jsonl
python3 lookup.py probe.json
```

### Reusing the table
- B3 uses aggro, stompy, control_combo and voltron. Omitting --pod in the CLI selects V20's balanced scheduler. Use multiples of 32 for whole blocks. Its restrictions differ from free sampling in the low-level game function. Explicit triples allow any repeats.
- B4 uses board, ramp, artifacts, graveyard, spells and control. Without --pod it samples independently with the Aragorn distribution. The pressure profile is fixed per game. Prepared combo intent averages 75% per opponent with conditional assembly 50%. These are inherited assumptions.
- Prefer a few fixed --pod cases. Seat 0 denotes the pilot internally. The seat field gives its zero-based position in the rotated turn order. For a fixed triple use multiples of 24 for all orders and positions. Repeat the same arguments with a different --deck and output name. Never pool brackets. Maximum 300 games per invocation and per case. Default turn limit 30.
- JSONL contains one record per attempt. Use outcome win, loss, draw, limit and error separately. Win requires the pod result. A first elimination and a damage lead have no victory value. Do not silently discard limits or errors. A failed run exits nonzero.
- Source code is self-contained. No original archive is imported at runtime.

### Adding a deck
Start with the structure of probe.json. Names label distinct card groups. Count creates individually tracked slots. Supported abstract actions are land, ramp (one permanent mana from the next turn), draw (two cards), engine (one additional card on each future turn), unit, stax, wipe, remove, protect and counter. Unit traits are listed in pilot.py. Mana is generic. Fixed costs for remove, counter, protect, wipe and stax are 2, 2, 1, 5 and 3. Unit commander only. Draws use a shuffled library with separate RNG. The pilot keeps 2–4 lands up to four mulligans with the first free. It applies command tax, simple main-phase priorities and the shared combat policy.

Use lookup.py with the deck path and optionally Kastral or Aragorn to retrieve general instructions, matching named cards and an explicitly chosen profile. For other card lists use lookup.select(names) directly. The instructions are for human review. Naming a unit after a real card does not execute its text. Replace Pilot in run.py for real decks. Preserve the active-seat conventions and pass only visible information into decisions. Use attack_bonus for deck rewards. Keep enemy policies independent of the pilot. Never pass combo plans or future draws into card decisions.

### Scope and limits
- B3 ports the calibrated opponent layer, including limited tokens, immediate Jetmir responses, and Control–Combo windows from turn 11. Value is absent. Ghalta applies power reduction after tax. The Ghalta green requirement is abstract. The pilot receives no free opponent answers.
- B4 ports the original sampled plans, line costs, staged artifact and tap lines, finite answer slots and response suitability. Generic pressure checks and bodies follow Commander_Testanweisung_v2. It shares combat with B3. Mana progression, targets, stax, answer timing, simplifications to combo pieces and partial coverage of named removal can alter outcomes. Generic checks are limited to one consumption per round. Responses to combo attempts use remaining slots separately. Opponents are abstract profiles, with no hidden full decks.
- The probe is deliberately limited. Its responses use the shared threat heuristics. No full priority stack, coloured mana, card-specific tutoring, complex triggers, arbitrary alternate wins or complete rules enforcement. The decks used in the original chats are not bundled. No Forge.
- Every successful game lists all 100 slots and records first access, play, successful normal spell resolution, spend on casts and direct damage. Reactions record payment, not guaranteed resolution. Affordable response windows are partial. Phase attribution, causal contributions, protection coverage, tutor attribution and commander-delay diagnostics remain incomplete. records.require_card_evaluation rejects these records for optimisation. Do not use them for card rankings or bracket calibration.

## B4 revision 0.3
The six combo plans, pressure rates and activation windows remain fixed. Background development now pays for a generic 3/3 commander with tax, reserves commanders needed for combo, supports a single reanimation, persistent draw engines, and prioritises affordable creatures over routine spells. The B4 opponent model is deck-independent. Stax tags and target priorities come from the pilot adapter.

Generic pressure and named spells share a one-use focus and finite answer positions. Opponents can use separate remaining answers against combos. Act approximates destruction, Deluge handles creatures within the paid threshold, Rift approximates creature bounce, and Chaos is not scripted. Named probabilities are inherited assumptions. The pilot adapter supplies actual card choices and compensation for certain removal spells. No claim of full priority handling.

A new Board and Ramp hypothesis uses the B3 aggro/stompy access chances (8% / 16% per development turn). Once per opponent, with three attack-ready bodies, five mana plus applicable tax buys a counterable trample boost until turn end. Board scales by creature count and Ramp by largest power. Not a measured metagame frequency. Combat targeting still permits all players to attack each other. The original B4 model primarily attacks the pilot and grants a background creature roll without payment. No forced targeting or free bodies were added to reproduce its win rate.

This shared version remains provisional for deck evaluation. The separate Aragorn adapter and experiment results are included in the sibling engine directory. Card rankings there are descriptive, not rankings of the generic probe.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](../../docs/GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
