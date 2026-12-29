# Zurgo playstyle and integration insights

This is the curated handoff for the submitted list in deck.txt. Card text in
cards.json is a snapshot. Verify the relevant text and timing when implementing
each interaction. The list and metadata came from codex/zurgo-integration at
2d40847. No previous win-rate estimates or provisional policy weights are
accepted as evidence of deck strength.

## User direction

- Preserve attack triggers, token production and sacrifice as the deck's
  identity. The requested B4 direction retains these mechanics and can use
  combat-combo routes.
- Prioritise early setup at one and two mana, with Zurgo around turn three
  where feasible. Consider the next turn's combined spells and interaction.
- Distinguish abilities triggered by any attack from abilities requiring
  the named creature to attack. Haste has different value for the two.
  Arena of Glory, Lightning Greaves and Rising of the Day are in this list.
  Do not assume every attack payoff requires haste.
- Evaluate instant-speed sacrifice outlets. After combat damage, check whether
  sacrificing can finish an opponent and whether the trade is worthwhile.
  Consider saving a valuable attacker with Reconnaissance and the value of
  mana or cards actually usable afterwards.

## Rules and decisions to validate

- Zurgo triggers when a creature token you control leaves the battlefield.
  If it was attacking, draw a card. Otherwise each opponent loses 1 life.
  Mobilize tokens enter tapped and attacking and are scheduled for sacrifice
  at the next end step. Track the actual departure time and attacking status.
- Reconnaissance removes an attacking creature from combat and untaps it.
  After damage, the end-of-combat step can still be relevant. Removing a
  token from combat before it leaves changes which Zurgo effect applies.
  Untapping alone produces no mana. Mana pools empty between steps and phases.
- Compare sacrifice before removal from combat with removal first. Check
  legal targets, available outlets, costs, trigger resolution, lethal damage,
  protection and opportunity cost. Do not assume sacrificing is always best.
  Martyr's Cause prevents damage and requires a creature sacrifice.
- Isshin and Windcrag in Mardu mode affect attack-caused triggers. Delney
  depends on the source creature's power. Firebender Ascension has its own
  trigger and counter condition. Validate each interaction individually.
- Mardu Siegebreaker's copies and the legend rule need separate handling.
  Check simultaneous creation, which permanent remains, and which triggers
  see the departures. Distinguish token copies from the original.
- Goblin Bombardment and Mayhem Devil may direct damage at legal targets.
  Phyrexian Altar, Ashnod's Altar, Phyrexian Tower and Warren Soultrader
  have different costs and outputs. Track real resources and timing.
- Test ordinary combat and recovery as well as synergy turns. Keep opposing
  responses, protection, other players' life totals and nonlethal sacrifices
  in the decision. Do not infer future draws or hidden cards.

These are test cases and decision priorities. Numeric utility weights and
specific action sequences remain to be validated in the actual game loop.
