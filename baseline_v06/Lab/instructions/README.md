# Historischer Katalog

Die folgenden Angaben dokumentieren den übernommenen Arbeitsstand. Für aktuelle Tests gelten [PRINCIPLES.md](../../../docs/PRINCIPLES.md), [SWAP_TESTS.md](../../../docs/SWAP_TESTS.md), [BRACKET_CONTRAST.md](../../../docs/BRACKET_CONTRAST.md) und [STRESS_TESTS.md](../../../docs/STRESS_TESTS.md).

## Commander play catalogue 0.1
Independent working draft • 23 December 2026 • B3 and B4

Use this as a decision guide and a set of acceptance checks. It contains no executable game engine. No entry is certified as calibrated across decks.

## Loading a new deck

1. Load general_Play.csv for default choices. Resolve legal moves from the actual game state and card text first. Never expose hidden future draws to the pilot.
2. Match cards_Reusable.csv by exact card name, including commanders and relevant generated or copied cards. Load opponent card mechanics only for opponents that use them. Verify unfamiliar faces, variants and interactions before reuse. A missing entry means unreviewed.
3. Load only the active deck's profile. For a new deck create a new profile with its win routes, engine priorities, mulligan needs and exceptions. Reference card IDs instead of duplicating mechanics. A profile may override a preference, never legality.
4. Select a separate, frozen opponent version and table schedule for the target bracket. Apply protocol_Measurement.csv independently of the pilot. Consult Commander_Testanweisung_v2.md for full reporting definitions. Do not feed outcome metrics into in-game decisions.
5. Run the relevant acceptance checks before relying on a port. Log source version, tested context, expected and actual outcome, and unresolved cases. Promote a correction to reusable status only after a positive and a negative case plus a check outside its original deck. Keep strategy preferences local unless independently supported.

## Example decisions

**Path of Ancestry** — G03 and G04 find payable options. C01 checks actual shared creature types and mana spent. K03 expresses the Bird deck's preference. In a Human deck the Bird preference is absent. A matching Human can still qualify.

**Katilda** — C14 describes available actions. A02 prefers mana for the Human engine. Another deck can prioritise a lethal team buff without editing C14.

**Kastral** — C18 determines triggers. K01 decides whether spreading attacks is profitable. Remove K01 when loading another deck, even when Kastral is absent from the battlefield but present in the library. A deck using Kastral in the 99 can opt into this preference explicitly while the ability is active.

## Evidence key

- V2 refers to Commander_Testanweisung_v2.md. These are requested procedures. They do not demonstrate implementation.
- K refers to Kastral_V19_Opponents.zip, under engine_v19. A test name identifies a source to inspect. Its coverage can be narrower than the proposed acceptance check. The V19 enemy audit used a different table distribution from the ordinary scheduler.
- A refers to Aragorn_Arena_Gross_Testpaket.zip, principally aragorn_land_challenge.py and aragorn_city_confluence_audit.py. The package covers land experiments. It does not establish coverage of the entire Aragorn pilot.
- U refers to project instructions and examples. Design and generalised entries require verification. All acceptance checks in this catalogue are proposed or adapted. No source simulation or regression suite was run here.
- sources.json identifies inspected snapshots by SHA-256. Source archives remain separate.

The independent Lab uses V20 opponent settings. Entries sourced from V19 retain their original evidence labels. The example pilot has no active deck profile.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](../../../docs/GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
