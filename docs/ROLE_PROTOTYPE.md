# Functional role prototype

> Historical prototype. For new analyses follow [Group Hypothesis Review](GROUP_HYPOTHESIS_REVIEW.md). Role tags remain useful; the model improvement was inconclusive.

The prototype reads an existing schema-2 package-context run. It does not run games or modify the deck or simulation engine. Aragorn annotations live in `projects/aragorn/role_tags.py`. Shared hierarchy and metadata are in `tools/card_roles.py`.

## Definitions

- Card type and mana value come from the pilot's card metadata. Early means MV 0–2, mid 3–4, late 5+. These are cost bands, not observed turns.
- Cards can have multiple functional tags. A child implies its parent. Tags describe potential jobs and do not prove an ability was available or used.
- Mana creature annotations distinguish one versus variable mana, available colours, and restrictions. A creature granting mana abilities is counted as one tagged permanent. Output is gross before activation costs.
- The commander and Intruder Alarm have individual identifiers. Other cards retain their identities for baseline adjustment and review.
- Board counts are distinct observed permanent names immediately before the cast. Tokens, opponents' permanents, and exact between-boundary removal times are unavailable. Land faces and conditional abilities may require richer future logging.

## Analysis

First cast of each card per game is the observation. Only wins, losses and draws enter. Limit outcomes are excluded. Descriptive tables use all valid games. A game may contribute several casts, so cast counts and distinct game counts differ.

The first 2,000 games train a regularised logistic model using card identity, turn, spell number, creature count, power and lands. A second model adds role counts and focal-role interactions. The remaining 3,000 games are used for log loss and Brier comparison. Bootstrap intervals resample games. This split was already examined in the earlier study, so it is a diagnostic split.

Residual contrasts compare observed outcomes minus baseline predictions for role presence versus absence. Joint contrasts use four cells for two board roles and calculate the difference of differences in residual means. At least 50 distinct games per cell are required. Standard errors cluster by game. The intervals are approximate and do not adjust for multiple comparisons. Neither residual contrasts nor raw win rates estimate causal swap effects.

## Reproduce

Install `requirements-package-analysis.txt` in a Python environment. From the repository root, choose a new output directory.

```sh
OPENBLAS_NUM_THREADS=1 python tools/analyse_card_roles.py \
  projects/aragorn/results/2026-12-28-b4-package-discovery-01 \
  /tmp/aragorn-role-prototype
python tools/render_role_prototype.py /tmp/aragorn-role-prototype
python -m unittest discover -s tools -p test_card_roles.py
```

The output directory contains the registry, full descriptive contexts, held-out contrasts, key-card contexts, metrics and HTML. Keep the original game shards and run manifest unchanged.

## Colour audit

The registry records front-face spell colours and colour identity separately.
The spell colour follows the pilot's `spellcols` function. Mana production is
a separate annotation. Colourless is represented by an empty list.

```sh
OPENBLAS_NUM_THREADS=1 python tools/analyse_color_contexts.py \
  projects/aragorn/results/2026-12-28-b4-package-discovery-01 \
  /tmp/aragorn-colour-review
cp projects/aragorn/results/2026-12-28-b4-role-prototype-01/heldout_{residuals,joint_roles}.csv /tmp/aragorn-colour-review/
python tools/render_color_review.py /tmp/aragorn-colour-review
```

The colour audit uses five game-level out-of-fold baseline predictions across
all valid games. It compares first casts with and without the commander
already on the battlefield. It also compares commander casts with and without
each creature colour already on the board. Multicoloured cards contribute to
each applicable colour. The comparison does not record trigger resolution.

The review of the previous role contrasts uses the original 2k/3k split and
retains the original intervals. Joint-role columns 00/01/10/11 mean neither,
B only, A only, both. These are observed contexts, with no deck changes.
