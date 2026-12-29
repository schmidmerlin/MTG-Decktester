# Zurgo sideboard preparation

The submitted commander and 99-card maindeck are unchanged. The exploratory
board contains 50 nonland candidates. The 12 front-face lands are stored
separately in `land_candidates.txt` and are excluded from exploratory input.
Ojer Axonil remains a creature candidate despite its land back face.
Mayor Tong of Chin Village is the alternate name of Drannith Magistrate.

`sideboard_cards.json` contains the Scryfall Oracle snapshots, including
face data where applicable. `sideboard_review.csv` records identity, type
and verification status. The name supplied by the user remains the pool key.

## Checks and limits

Run `python -m projects.zurgo.sideboard_preflight` to validate the pool and
regenerate the review. Run `python -m unittest projects.zurgo.sideboard_tests`
for the pool and sampling checks. The submitted-list checksum excludes the
editable testboard.

The seed-based variant builder samples six distinct maindeck slots and six
distinct testboard cards. Main-deck lands remain eligible for removal, as in
the free exploratory workflow. With no incoming lands, this can reduce land
counts. Record those counts in the eventual run. The commander is never sampled.
The builder refuses unverified cards by default. Its dry-run override is for
sampling tests only.

For current implementation progress, test evidence, remaining gaps and the
diagnostic gate, see [SIDEBOARD_VERIFICATION.md](SIDEBOARD_VERIFICATION.md).
The runner refuses to start until the selected pool passes preflight.
