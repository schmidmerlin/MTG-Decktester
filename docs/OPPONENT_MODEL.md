# Opponent targeting and permanent types

B3 and B4 use the public board state when choosing among legal targets. A bounded board-threat bonus breaks ties and influences close choices while retaining card importance and each bracket's existing action probabilities. No seat receives a pilot-specific bonus. These heuristics remain approximations and do not infer hidden hands.

Mana rocks are individual artifact permanents. Removing or phasing one changes available mana by one rock. Cast rocks can be countered. A piece can have multiple card types, including artifact creature and enchantment creature. Removal checks the relevant types and retains distinct destroy, exile, bounce and phase behavior. Real pilot permanents use card metadata; generic opponent actions use the model's assigned types. Generic actions are abstractions and do not identify a real card.

Noncreature cast triggers use the modeled spell type. No additional noncreature spell tracking is collected. The previous bracket comparison remains historical because targeting and permanent handling changed. Do not pool results across these versions.

Focused tests cover multi-type targets, individual rocks, phasing and threat selection. Run the Lab and Aragorn adapter test suites before new calibration. A new bracket comparison requires fresh games under the same model version and matched conditions.

Farbvarianten, Kartenpools und vorgeschlagene Interaktionsdichten stehen in [OPPONENT_ARCHETYPES.md](OPPONENT_ARCHETYPES.md).

Farbvarianten und Antwortvorräte werden in `Lab/profile_answers.py` je Gegner und Seed festgelegt. Kartenpositionen, Zieltypen, Kosten und Verbrauch begrenzen die verfügbaren Antworten. B3 und B4 verwenden dieselbe Interaktionslogik. Die frühere globale B4-Fokuslogik steuert die Interaktion nicht mehr. Siehe [OPPONENT_ARCHETYPES.md](OPPONENT_ARCHETYPES.md) für Annahmen und Grenzen.
