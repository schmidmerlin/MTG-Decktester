# Zurgo sideboard · qualitative evaluation

## Scope

This is a deck-fit assessment of the 50 nonland candidates against the
submitted Zurgo Stormrender list. It uses the saved Scryfall Oracle snapshots
in `sideboard_cards.json` and the maindeck text in `cards.json`. No sideboard
games have been played. These are provisional hypotheses, not measured win
rates or recommendations to change the submitted deck.

**Strong** means a compelling role relative to the current list. **Uncertain**
means a credible candidate with a material dependency or opportunity cost.
**Weak** means the current list has a poor fit or better alternatives for
the slot. Situational cards can still be valuable in the right matchup.

Zurgo draws when a creature token you control leaves while attacking. A
nonattacking token leaving instead makes each opponent lose 1 life. Token
creation, attack triggers, sacrifice outlets and noncombat damage are
therefore different resources. Isshin and Mardu-mode Windcrag Siege
multiply attack-caused triggers, not ordinary death or enters triggers.
Grim Hireling generates two Treasures per player hit by combat damage from
one or more of your creatures. Existing sacrifice outlets and the high
density of token payoffs make both redundancy and marginal gains important.

## First candidates to validate

1. **Anointed Procession, Venerated Stormsinger, Marionette Apprentice** improve
   the token and sacrifice plan directly.
2. **Aggravated Assault, Karlach, Fury of Avernus** add combats. Test mana
   availability and trigger ordering before claiming repeatable loops.
3. **Ojer Axonil, Solphim, Mayhem Dominus** amplify noncombat damage. Separate
   damage from life loss when measuring their contribution.
4. **Jeska's Will, Demonic Tutor, The One Ring** improve access and resources.
   Their value depends on timing and the opportunity cost of removed cards.
5. **Ranger-Captain of Eos, Flare of Fortitude, Dawn's Truce** provide
   protection windows with different costs and limitations.

Prioritise these for game-path validation, then evaluate interaction and
accelerants in the intended B3/B4 environment. The ordering is qualitative,
not a measured ranking.

## All nonland candidates

| Card | Rating | Deck-specific assessment |
|---|---|---|
| Abrade | Uncertain | Flexible instant for a creature with 3 damage or an artifact. The damage ceiling and existing premium removal limit its marginal value. |
| Aggravated Assault | Strong | Repeatable extra combats refresh mobilize and attack triggers. Grim Hireling can supply up to six Treasures from three opponents hit; each activation needs five mana including RR and is sorcery-speed. Protect the attackers and count available red mana before looping. |
| Anointed Procession | Strong | Doubles creature tokens and Treasures, including mobilize output. Excellent with Purphoros, sacrifice outlets and token copies. Four mana without an immediate token source is slow. |
| Archivist of Oghma | Uncertain | Flash gives a cheap body and draws on opponents' library searches, including fetches. Value depends on actual search frequency; weak when opponents rarely search. |
| Bartolomé del Presidio | Strong | Free repeatable sacrifice of another creature or artifact grows it. Convert temporary attackers and spare artifacts at instant speed; sacrifices can trigger Mayhem Devil and Zurgo when appropriate. Competes with existing outlets. |
| Battle Angels of Tyr | Uncertain | Flying and myriad can produce attacking copies for Zurgo when they leave. Four mana and WW are demanding. Draw, Treasure and life depend on the damaged player's resources compared with every other player. |
| Blade Historian | Strong | Attacking creatures gain double strike, including tokens entering attacking. A strong finisher with wide boards and combat-damage Treasure triggers. Four hybrid mana, no haste, and no payoff without attackers. |
| Blood Artist | Strong | Drains one target and gains life for every creature death, including opponents' creatures and its own. Sacrifice outlets and wipes fuel it. Unlike Elas, it targets one player per trigger rather than draining everyone. |
| Bloodghast | Uncertain | Landfall returns it from the graveyard and feeds sacrifice outlets. It is a nontoken, so its departure does not trigger Zurgo. No blocking and conditional haste reduce its standalone value. |
| Bolas's Citadel | Strong | Powerful top-of-library access and a ten-nonland-permanent sacrifice finisher. Token production fuels the finish. Six mana with BBB, life costs and a land on top can stall it. |
| Braids, Cabal Minion | Uncertain | Each upkeep forces the active player to sacrifice an artifact, creature or land. Tokens can absorb your cost, but opponents choose their own permanent and may sacrifice expendable pieces. No immediate sacrifice outlet. |
| Carrion Feeder | Strong | One-mana, free repeatable creature sacrifice grows a threat and enables death payoffs. It cannot block. Its Zombie type also enables Gravecrawler if both are present. |
| Chrome Mox | Strong | Early mana fixing for fast commander deployment. Imprinting a nonartifact, nonland card costs a card and only produces its colors. Compare the lost card with the tempo gained. |
| Dark Ritual | Uncertain | One black mana becomes BBB, accelerating black spells and generic costs. One-shot acceleration costs a card and cannot pay the white or red pips of Zurgo. |
| Dauthi Voidwalker | Strong | Replaces opponents' cards entering graveyards with exile and void counters. Can tap and sacrifice itself to play a marked card this turn, respecting normal timing. Shadow gives evasive pressure; the graveyard disruption is asymmetric. |
| Dawn's Truce | Strong | Two-mana hexproof protects you and your permanents. Promising a card to an opponent also grants your permanents indestructible. The gift is a real cost, and neither mode stops untargeted exile. |
| Demonic Tutor | Strong | Finds any card directly to hand for two mana. Can find an outlet, payoff or protection according to the board. Sorcery timing and the mana spent before casting the target matter. |
| Enlightened Tutor | Strong | One-mana instant finds an artifact or enchantment such as Skullclamp, Phyrexian Altar or Purphoros. Puts it on top rather than into hand, so arrange a draw and account for the card disadvantage. |
| Flare of Fortitude | Strong | Protects life total and grants hexproof and indestructible to permanents. May sacrifice a nontoken white creature instead of paying 2WW. Mobilize tokens cannot pay that alternative cost; exile and sacrifice can still remove permanents. |
| Forsaken Miner | Uncertain | Can return from the graveyard for B when you commit a crime. Removal and targeted pings can enable repeated returns into sacrifice outlets. Requires targeting opponents or their resources and available black mana. |
| Gamble | Uncertain | Cheap unrestricted tutor, but discards a random card after putting the search result in hand. Graveyard recovery can mitigate the risk. Compare with safer tutors and the size of the hand. |
| Gravecrawler | Uncertain | One-mana graveyard recast plus a sacrifice outlet can repeat if you control another Zombie. Carrion Feeder supplies one, but the submitted maindeck lacks a reliable Zombie enabler. Do not assume the loop is available. |
| Helping Hand | Uncertain | Recovers a creature of mana value 3 or less tapped for W. Good for a lost engine or sacrifice outlet, but sorcery speed and the mana-value limit narrow the targets. |
| Impact Tremors | Strong | Every creature entry damages each opponent, including mobilize tokens. Cheap, persistent and redundant with Purphoros. Works without combat damage connecting. |
| Iroas, God of Victory | Strong | Menace and damage prevention for attacking creatures help a wide combat plan. Indestructible, but may not be a creature below seven red/white devotion. Does not protect from exile or sacrifice. |
| Jeska's Will | Strong | With Zurgo on the battlefield as it is cast, both mana and three exiled cards are available. Without a commander choose one. Mana scales with an opponent's hand and exiled cards must be played this turn. |
| Karlach, Fury of Avernus | Strong | Your first attack each turn untaps attacking creatures and gives first strike, followed by another combat. Karlach need not attack. Trigger ordering with mobilize matters for which tokens untap. Five mana is the main cost. |
| Marionette Apprentice | Strong | Fabricate can create a Servo or put a counter on it. Other creatures or artifacts going from your battlefield to the graveyard drain each opponent, including sacrificed Treasures. Strong with the existing outlets. |
| Mayor Tong of Chin Village | Strong | Alternate name of Drannith Magistrate. Opponents cannot cast spells outside their hands, including from the command zone and exile. Your own casts remain legal. High disruption, but no token payoff. |
| Mox Amber | Uncertain | Free artifact mana depends on the colors of legendary creatures or planeswalkers you control. Zurgo enables all three colors, but the card can be dead before a legend resolves. |
| Mox Diamond | Strong | Zero-mana artifact fixes all colors if a land is discarded as it enters. Strong acceleration with spare lands, costly when keeping a land-light opening hand. |
| Mox Opal | Uncertain | Free any-color mana with metalcraft. Existing altars, Skullclamp and Treasures help, but three artifacts must remain on the battlefield when activated. Do not count nonartifact Warrior tokens. |
| Ojer Axonil, Deepest Might | Strong | Raises small red noncombat damage to opponents to its power. Works with Purphoros, Goblin Bombardment and other red damage sources, not life loss from Zurgo or Blood Artist. Dies into a tapped land and has a conditional transform-back ability. |
| Ophiomancer | Strong | Each upkeep can create a deathtouch Snake if you control no Snakes. Sacrificing it between upkeeps supplies repeated tokens and death triggers. Nonattacking departures drain via Zurgo rather than draw. |
| Opposition Agent | Uncertain | Flash disrupts opponents' library searches and gives access to cards found. Especially useful against tutor-heavy B4 pods; keep 2B available. Less useful when searches are rare. |
| Orcish Bowmasters | Strong | Flash, an enter trigger, and extra opponent draws produce targeted damage and amass. Amass creates an Army token if needed or adds counters to an existing Army; subsequent tokens are not created each time. |
| Pyroblast | Uncertain | One red mana counters a blue spell or destroys a blue permanent. It can target a nonblue spell or permanent but then has no effect. Value depends on blue opponents and open mana. |
| Ragavan, Nimble Pilferer | Uncertain | Early unblocked hits generate Treasure and access to an opponent's top card. Dash grants haste at extra cost and returns it at end step. Blockers and reduced late-game value limit reliability. |
| Ranger-Captain of Eos | Strong | Finds a creature of mana value 1 or less, such as Ocelot Pride, Esper Sentinel or Viscera Seer. Sacrifice it to stop opponents casting noncreature spells for the turn. Does not stop abilities or creature spells. |
| Red Elemental Blast | Uncertain | Efficient blue-only counter or destruction. Unlike Pyroblast, its targets must be blue. Strong in blue-heavy pods and nearly blank elsewhere. |
| Redirect Lightning | Uncertain | Redirects a single-target spell or ability. Pay R plus 5 life or 2 additional mana. Competes with Deflecting Swat and requires a legal new target; useful when Swat is unavailable. |
| Simian Spirit Guide | Uncertain | Exiling it from hand produces one red mana immediately. Useful for a critical early turn or protection window, but consumes a card without leaving a permanent. |
| Solphim, Mayhem Dominus | Strong | Doubles noncombat damage from your sources to opponents and their permanents, including Purphoros and Goblin Bombardment. Does not double life loss or combat damage. Indestructible counter costs mana/life and two discarded cards. |
| Stridehangar Automaton | Uncertain | Adds a Thopter artifact creature token when an effect creates artifact tokens, including Treasures and Servos. Ordinary mobilize Warriors are not artifacts. Better with frequent Treasure production than with the core token package alone. |
| Swiftfoot Boots | Uncertain | Haste and hexproof help Zurgo or a key attacker. Equip costs 1, and the list already has Lightning Greaves and haste support. Unlike shroud, hexproof permits your own targeting. |
| The One Ring | Strong | Repeatable card draw and a protection turn for you when cast. Indestructible helps it survive destruction. Burden counters drain life at upkeep, and protection does not shield your permanents. |
| Vampiric Tutor | Strong | Instant-speed unrestricted topdeck tutor for B and 2 life. Zurgo's attacking-token departure can draw the chosen card, as can Skullclamp. Without a draw effect, the card arrives later. |
| Vandalblast | Uncertain | One red destroys an opposing artifact; overload for 4R clears all opposing artifacts without targeting. Strong versus artifact-heavy boards, including artifact lands. Low impact against few artifacts. |
| Venerated Stormsinger | Strong | Mobilize 1 adds an attacking token, and its own or another creature's death drains every opponent and gains life. Strong with Isshin and sacrifice outlets. Four mana and no innate evasion limit it. |
| Vindicate | Uncertain | Destroys any target permanent, including lands, for 1WB. Broad coverage but sorcery speed and no exile make it compete with Anguished Unmaking and other interaction. |

## Separate land candidates

These remain outside the exploratory testboard. The following is a preliminary
land assessment, with no assumption that they should replace a submitted land.

| Land | Rating | Consideration |
|---|---|---|
| Starting Town | Strong | Untapped on turns 1–3 of the game, with any-color mana for 1 life. Enters tapped later. Good early fixing. |
| Ancient Tomb | Strong | Two colorless mana immediately for 2 damage. Accelerates generic costs but cannot pay Zurgo's colored pips; repeated damage matters. |
| Bojuka Bog | Uncertain | Tapped black source with a targeted graveyard exile trigger. Excellent against recursion at the cost of tempo. |
| Dalkovan Encampment | Strong | Conditional untapped white source. Paying 2W and tapping sets up two attacking Warriors for each attack that turn, synergistic with Zurgo. Competes for mana. |
| Elegant Parlor | Uncertain | Tapped RW land with Mountain and Plains types and surveil 1. Fetchable by relevant fetch lands; tempo cost is real. |
| Nomad Outpost | Weak | Always tapped despite three colors. The list already has substantial fixing and values early untapped mana. |
| Raucous Theater | Uncertain | Tapped BR land with Swamp and Mountain types and surveil 1. Fetchable; graveyard setup and fixing must justify the delay. |
| Shattered Sanctum | Strong | WB source untapped with two other lands. Reliable from the third land drop, but tapped early. |
| Sundown Pass | Strong | RW source untapped with two other lands. Similar timing tradeoff to Shattered Sanctum. |
| Turbulent Moor | Uncertain | Plains Swamp types and WB mana. Untapped only if opponents control at least eight lands in total; check actual pod development. |
| Turbulent Steppe | Uncertain | Mountain Plains types and RW mana. The same opponent-land threshold can make it slow early. Fetchable. |
| Vault of the Archangel | Uncertain | Colorless source with a 2WB, tap activation granting your creatures deathtouch and lifelink for the turn. Useful for combat and Ocelot Pride, but expensive and weak for early fixing. |

## Testing priorities

First validate the unique rules and pilot decisions for repeat combats,
tutors, mana artifacts, token replacement effects, recursion and protection.
The Strong label is a hypothesis about fit, not permission to skip the
game-path checks. In particular, do not assume infinite combats or a
Gravecrawler loop without verifying resources and legal timing.

Then run the exploratory design separately for B3 and B4. Track actual
land counts when lands are swapped out, access and played sample sizes,
and the effect of opponent behaviour. The current sideboard preflight
has no game-path certifications. No new simulation or deck changes were
made for this assessment.
