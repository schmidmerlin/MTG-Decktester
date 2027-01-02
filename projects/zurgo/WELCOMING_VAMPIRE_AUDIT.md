# Welcoming Vampire audit

The pilot triggers for other creatures entering under its control with
current power at most 2. The trigger is limited to once per turn per
Vampire, including turns of other players. Trigger doubling is handled by
the existing trigger queue. The trigger draws a card on resolution.

The pilot now prioritises casting Vampire when an affordable qualifying
creature is already in hand. This uses only visible information and
preserves the existing response and tutor policies. It does not predict
future draws.

Focused game-path tests cover self entry, power 3 exclusion, power 2
inclusion, multiple entries, turn reset, opponent turns and cast order.
Run `python -m unittest projects.zurgo.randomswap_tests`.

The earlier randomswap used the previous pilot. Its 15.9% WR Drawn
(44 games) and 102 resolved triggers remain historical results.
The revised deployment policy has not yet been statistically evaluated.
