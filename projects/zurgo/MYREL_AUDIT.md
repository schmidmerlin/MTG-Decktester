# Myrel, Shield of Argive

Myrel triggers only when Myrel is declared as an attacker. Each resolution
counts Soldiers currently controlled, including Myrel herself. The resulting
1/1 colorless artifact Soldier tokens enter the battlefield without attacking.
Isshin and Mardu Windcrag Siege can add trigger instances.

During the pilot's turn Myrel prevents opposing spells and activation of
artifact, creature and enchantment abilities. The Lab's named response pools
represent spells. Explicit opponent casts now respect the same restriction.
The abstract opponent model does not separately simulate every activated
ability, including land and planeswalker abilities, which Myrel does not stop.

Evidence: `myrel_audit_tests.py` covers attack conditions, token types and
positions, repeated triggers and casting restrictions across turns.
