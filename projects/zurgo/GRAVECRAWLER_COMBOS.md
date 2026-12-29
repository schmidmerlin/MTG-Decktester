# Gravecrawler in the Zurgo pilot

## Rules and deck interactions

Gravecrawler costs {B} to cast from the graveyard while its controller controls
a Zombie. Its own card in the graveyard does not qualify. A Zombie on the
battlefield qualifies even if tapped. Normally this is a main-phase creature
cast with an empty stack. Losing the Zombie after the spell is cast does not
undo the cast. See the [Wizards release notes](https://magic.wizards.com/en/news/feature/double-masters-2022-release-notes-2022-06-24).

| Setup | Result |
| --- | --- |
| Gravecrawler + Phyrexian Altar + another Zombie | Sacrifice for {B}, recast for {B}. Repeat cast, entry and death events. No inherent damage or net mana. |
| Gravecrawler + Pitiless Plunderer + free creature sacrifice outlet + another Zombie | Death makes a Treasure that can pay {B}. Carrion Feeder supplies both the outlet and Zombie. Goblin Bombardment or Viscera Seer needs a separate Zombie. |
| Gravecrawler + Warren Soultrader + Blood Artist or Elas | Warren is a Zombie and creates the Treasure. Paying life is sustainable if the life gain resolves and is not prevented. Elas gains life on entry. |
| Gravecrawler + Ashnod's Altar | Produces {C}{C}, which cannot pay {B}. Additional black mana or another resource engine is required. |
| Gravecrawler + Blood Artist, Impact Tremors, Purphoros, Warleader's Call, Mayhem Devil or Elas | These provide relevant payoffs only when a repeatable sacrifice and mana path exists. Zurgo itself cares about creature tokens, so Gravecrawler does not directly trigger Zurgo. |

Other possibilities include Yawgmoth sacrificing Gravecrawler to draw and
place a counter. Each activation costs life and the card draw is mandatory.
With sufficient life gain, black mana or Treasures this can be a powerful
finite draw line. The dedicated loop policy does not automate this line.
Warren without life gain is limited by life, and a Treasure alone is not a
repeatable sacrifice outlet. Graveyard exile, removal of the other Zombie,
counterspells, life-gain prevention and damage prevention can interrupt lines.

## Testing policy

The Zurgo sideboard pilot now executes supported profitable loops with actual
sacrifices, mana payments and casts in its main phases. It does not declare a
win from card presence. It stops on a lost requirement, failed cast, game end
or a diagnostic budget of 128 iterations (8 for a Treasure-only payoff).
The budget is an approximation and may understate long loops. The pilot does
not model a full opponent response to each iteration or optimize every
possible sacrifice sequence. The focused tests cover both brackets, lethal
payoffs, missing Zombies, insufficient black mana, Treasure and life costs.

Previous B3 results used the older policy and remain historical. Any new
statistical comparison should use a single code revision for all variants.
Retest Gravecrawler, Carrion Feeder, Phyrexian Altar, Pitiless Plunderer,
Warren Soultrader and the payoffs with paired seeds and seats. Inspect
actual casts, deaths, Treasure spending and winning route. Keep incomplete
games separate and report the loop budget if reached. Do not infer a combo
win from a high drawn win rate or from simply drawing both pieces.
