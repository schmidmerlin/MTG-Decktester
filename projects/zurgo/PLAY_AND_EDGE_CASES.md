# Zurgo – Play decisions and card implementation review

## Scope

Based on the first N300 run on `codex/zurgo-n300-20261229`. This is a
handoff for the next development chat. The findings below come from
inspection of the submitted list, the Oracle snapshot, the existing code
and aggregated N300 results. No new games were run for this review.

Keep the shared Python engine and B3/B4 opponent profiles unchanged.
Implement and test corrections in the Zurgo project through existing
interfaces. Preserve the submitted deck list. No new N300 run without
an explicit request.

## 1. Early sequencing

Zurgo has no fixed turn target. Without another token source, his own
Mobilize can start the draw engine. With other token sources already in
play, Zurgo becomes particularly useful when a sacrifice outlet is ready.
Turn 4 or 5 can be the better choice.

An ideal sequence is a one-mana sacrifice creature such as Viscera Seer
on turn 1, an attack-based token source such as Stadium Headliner or
Ainok Strike Leader on turn 2, and Zurgo on turn 3 if the mana works.
This allows tokens to be sacrificed while attacking to draw cards.
Opponents may deliberately leave small 1/1 attackers unblocked to deny
the draw. Do not assume they will block.

Compare casting Zurgo now with playing a sacrifice outlet, a mana engine
or both. Ashnod's Altar, Phyrexian Altar, Phyrexian Tower and Warren
Soultrader have different costs and outputs. Consider casting further
creatures with the mana actually available, subject to timing and colours.
As long as there are strong alternative plays, Zurgo can wait.

The current `full_adapter.py::play_main` gives the commander a score of
12, while several engines receive 8 or 10. This does not fully express
the desired situational sequencing. Test different opening hands with
and without token sources, sacrifice outlets, mana engines and protection.
Record legal alternatives, available mana, chosen play and immediate payoff.

## 2. Attacking, sacrificing and Reconnaissance

Zurgo need not attack for his leave-the-battlefield ability to trigger.
Mobilize requires the relevant creature to attack. A token entering
tapped and attacking was never declared as an attacker and does not
trigger its own attack abilities.

Zurgo checks whether a creature token was attacking when it left.
An attacking token leaving draws a card. Otherwise each opponent loses
1 life. This life loss is not damage or commander damage. Exile and
bounce can also trigger Zurgo. Phasing does not. A noncreature Treasure
does not trigger Zurgo. Count simultaneous departures individually.

Reconnaissance costs zero to activate. It removes a target attacking
creature you control from combat and untaps it. It does not sacrifice it.
Compare these lines in the actual game path

1. Sacrifice an attacking token before damage. Zurgo draws, but the
   token will not deal combat damage or produce combat-damage triggers.
2. Deal damage, then sacrifice a surviving token before the end of
   combat. Zurgo still draws. Account for first strike and blockers.
3. Use Reconnaissance after damage, then sacrifice the token later.
   It is no longer attacking, so Zurgo causes life loss instead.
4. Leave a Mobilize token until the delayed sacrifice at the next
   end step. It normally is no longer attacking.
5. Keep a useful creature alive. Compare the value of untapping it,
   keeping it in combat or sacrificing it for a real benefit.

A blocked attacker remains blocked if its blocker leaves. Trample can
change the result. Mana empties at the end of each step and phase, so
combat mana cannot be saved for the postcombat main phase.

The inherited `review_adapter.py::end_combat` offers delayed attacking
tokens to sacrifice outlets before using Reconnaissance. Check whether
it accounts for costs, useful mana, damage, card draw, surviving
creatures and other token sources. The fixed order may miss better lines.

## 3. Mardu Siegebreaker and Zurgo

Mardu Siegebreaker can exile another target creature you control when
it enters. Its attack trigger creates a tapped attacking token copy
of the exiled card for each opponent. The tokens are sacrificed at the
beginning of your next end step.

Test a nonlegendary copy first. With Zurgo on the battlefield, sacrificing
these copies during combat can draw cards. Leaving them until the end
step normally produces life loss instead.

With Zurgo as the exiled card, the copies enter simultaneously and the
legend rule applies before a player receives priority. Track which
Zurgo survives, which copies were attacking when they left, and the
abilities that see the event using last known information. Do not
assume one guaranteed draw per copy. A token copy of a commander is
not itself a commander. Test the original commander, command zone
choice, linked exile, early removal of Siegebreaker and return of the
exiled card separately.

`integration_cards.py::link_creature` currently prefers noncommanders
when available. Compare the Zurgo line with other legal exile targets
instead of always using that preference.

## Trigger ordering is a core late-game decision

When several abilities you control trigger together, choose their order
on the stack. The last ability placed resolves first. Include the
order in the pilot's decisions and record the actual resolution order.
Do not reorder abilities that have already resolved or treat a reflexive
trigger as if it were on the stack at attack declaration.

**Redoubled Stormsinger and Caesar**

- Resolve Caesar first when sacrificing another creature and choosing
  the Soldier mode can create new creature tokens for Redoubled to copy.
  Caesar's reflexive ability and its selected modes must resolve before
  Redoubled for those tokens to be included.
- Resolve Redoubled first when its copies are more valuable as immediate
  sacrifice fodder for Caesar, or when the available token count and
  chosen modes favour that line. Copies enter attacking, so they can
  be sacrificed while attacking for a Zurgo draw.
- Compare both legal orders with available sacrifice outlets, token
  entries this turn, Caesar's optional sacrifice and two selected modes,
  Zurgo's presence, lethal damage and protection. Redoubled copies
  creature tokens that entered this turn, including nonattacking ones.
  It checks the relevant tokens when its ability resolves.
- Test with no eligible tokens, with existing tokens, with Caesar's
  Soldier mode, and with token multipliers. Avoid recursively including
  copies created by the same resolving ability.
- Also compare orders with attack-trigger multipliers and other token
  producers. Triggered abilities from the same player may be ordered
  together, but triggers generated during resolution go onto the stack
  at the appropriate later point.

The pilot should choose based on the visible board and legal choices.
Record both candidate orders and the resulting token, draw, damage and
sacrifice outcomes in targeted tests. Do not assume one order is always
best. Inspect whether the current `resolve_attack` and trigger queue
actually expose ordering choices or always use a fixed sequence.

## 4. Winning in the late game

Compare the available paths when combat is stalled or the board has been
cleared repeatedly

- Purphoros and Warleader's Call reward creature entries. Count actual
  triggers and damage prevention across all opponents.
- With Zurgo present, sacrificing nonattacking creature tokens causes
  life loss for each opponent. Elas and Sephiroth may add death triggers.
  Check whether the line can eliminate all remaining opponents.
- Sacrificing during combat draws cards with Zurgo. Skullclamp can add
  two cards when the equipped creature dies. A creature dying from
  zero toughness was not sacrificed.
- Goblin Bombardment deals targeted damage. The Altars and Warren
  Soultrader generate resources. Check costs and whether those resources
  can still be used in the current step or phase.
- Aurelia provides an additional combat. Re-evaluate declared attacks,
  Mobilize, copies, available outlets and surviving attackers. An
  additional combat does not itself add a main phase.
- Porcelain Gallery changes base power and toughness. Account for
  counters, blockers, protection and recovery after a wipe.

## 5. High-priority findings

These are code findings or hypotheses for testing. Conditional win rates
cannot establish a card's causal contribution. B4 had 47 wins in 297
completed games, or 15.8%. The access metric includes the recorded
access events and should not be treated as natural draws only.

| Card | B4 access WR | B4 played WR | Review |
| --- | ---: | ---: | --- |
| Caesar, Legion's Emperor | 10.0% (60) | 28.6% (14) | High priority, concrete mode restriction |
| Voice of Victory | 14.3% (56) | 16.7% (48) | High priority, check spell restriction |
| Ajani, Nacatl Pariah | 22.0% (50) | 28.6% (35) | Complex transformation and mode choice |
| Skullclamp | 15.1% (53) | 13.7% (51) | Restricted equip policy |
| Windcrag Siege | 20.0% (45) | 20.0% (35) | Check mode and additional triggers |
| Rising of the Day | 18.8% (48) | 19.0% (42) | Check extra attacks enabled by haste |
| Mardu Siegebreaker | 30.6% (49) | 50.0% (20) | Stronger signal, but target choice matters |

### Caesar

In `integration_combat.py::resolve_attack`, the visible policy only
sacrifices tokens and always creates Soldiers plus either damage or a
card draw. The Oracle text allows sacrificing another creature and then
choosing any two different modes. Caesar need not attack himself.
Test the reflexive trigger, legal target selection, token count at
resolution and life loss from the draw mode. The damage mode is
currently recorded as direct life loss in the visible branch. Check
damage prevention and damage triggers.

### Voice of Victory

Mobilize 2 is present. No explicit Voice spell restriction was found in
the inspected Zurgo response methods. Verify inherited paths as well.
During your turn opponents cannot cast spells, but can still activate
legal abilities. Test protection of important spells and combat lines
during your turn and normal responses during opponents' turns.

### Ajani

Check the Cat token on entry, the optional transform after another
controlled Cat dies, exile and return transformed, loyalty costs and
legal targets. The visible walker policy chooses +2 when Cats exist and
reaches the 0 ability only without Cats. Compare the value of a new Cat
and conditional damage with +2 and −4. The 0 ability creates a reflexive
trigger and requires another red permanent for the damage. Test
noncreature targets and players where legal. B4 access WR is above the
deck's overall WR, so the concern is implementation complexity and
decision quality, not evidence that Ajani is weak.

### Skullclamp and sacrifice outlets

`full_adapter.py::activate_equipment` restricts choices to tokens with
toughness 1. Test useful non-token creatures, modified toughness, equip
timing, shroud, death triggers and the opportunity cost of mana.
For Yawgmoth, Martyr's Cause, Viscera Seer and the Altars, compare
available sacrifices and legal timing. Martyr's Cause prevents damage
from a chosen source, which can matter across multiple damage events.

## 6. Other difficult interactions

- **Hammers of Moradin:** Myriad copies enter attacking and do not
  trigger their own attack abilities. Check separate targeted tap
  effects and exile at end of combat. Exile is not sacrifice.
- **Redoubled Stormsinger:** Copy creature tokens that entered this
  turn, including nonattacking ones. Track copyable values, simultaneous
  entry, delayed sacrifice and additional combats.
- **Isshin, Windcrag Siege, Delney and Firebender Ascension:** distinguish
  attack-caused triggers, source power, quest counters and copied
  abilities. Check the fourth counter and multiple sources. Verify
  that entering attacking does not count as declaring an attack.
- **Ocelot Pride, Mondrak and Elspeth:** check life gained this turn,
  city's blessing, token replacement effects and copies of eligible
  noncreature tokens. Avoid recursively copying tokens created during
  the resolving copy effect.
- **Sephiroth:** track other creature deaths and the fourth resolution
  of the relevant ability in one turn. Check transformation, emblem,
  targeted life loss and sacrifice choices on attack.
- **Dollmaker's Shop / Porcelain Gallery:** check door unlocks, Toy
  conditions and dynamic base power and toughness.
- **Grim Hireling, Professional Face-Breaker and Pitiless Plunderer:**
  count combat damage to each player and relevant deaths. Treasures
  are noncreature tokens. Face-Breaker's exiled card can be played only
  within its permission and timing restrictions.
- **Protection and removal:** test Clever Concealment, Teferi's
  Protection, Deflecting Swat, Untimely Malfunction, Boros Charm and
  Flawless Maneuver with legal costs, targets and timing.
- **Lands and modal cards:** check Arena of Glory, Shizo, Sokenzan,
  Eiganjo, Minas Tirith, fetchlands and modal double-faced cards for
  costs, colours, entry conditions and usable hand cards.

## 7. Verification order

1. Reproduce Caesar and Voice in deterministic game states. Test both
   Redoubled/Caesar resolution orders and other consequential trigger orders.
2. Compare Zurgo sequencing and sacrifice timing with Reconnaissance.
3. Check Skullclamp and Mardu Siegebreaker choices.
4. Test Ajani's modes and transformation, followed by the remaining
   complex cards listed above.
5. Run focused tests and regressions, then short fixed-seed B3/B4
   diagnostics. Record actual actions, alternatives and state changes.
6. Document unresolved cases. Keep the shared engine and opponents
   unchanged. Request a new N300 run only after the relevant corrections
   have been validated and a new run is authorised.

The N300 data contains aggregate counters rather than complete decision
logs. Low played WR can reflect selection effects. Use it to prioritise
checks, then verify the actual game path before attributing losses to a
specific card or decision.

