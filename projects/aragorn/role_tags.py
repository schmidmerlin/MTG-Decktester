"""Aragorn-specific functional annotations. Roles may overlap."""

# Names are curated for the current deck only. No tags are inferred from rules text.
GROUPS = {
    "mana_creature": "Avacyn's Pilgrim|Birds of Paradise|Bloom Tender|Delighted Halfling|Elvish Mystic|Fyndhorn Elves|Heronblade Elite|Inga and Esika|Llanowar Elves|Noble Hierarch|Selvala, Heart of the Wilds",
    "mana_artifact": "Arcane Signet|Sol Ring",
    "mana_engine": "Kinnan, Bonder Prodigy|Chulane, Teller of Tales|Enduring Vitality|Galadriel, Light of Valinor|Professional Face-Breaker",
    "draw": "Arcane Denial|Archivist of Oghma|Beast Whisperer|Chulane, Teller of Tales|Esper Sentinel|Galadriel, Light of Valinor|Kutzil, Malamet Exemplar|Mass Appeal|Mentor of the Meek|Professional Face-Breaker|Selvala, Heart of the Wilds|The One Ring|The Queen of Dale|Welcoming Vampire",
    "tutor": "Captain Sisay|Eladamri's Call|Green Sun's Zenith|Ranger-Captain of Eos|Recruiter of the Guard",
    "counter": "Arcane Denial|Fierce Guardianship|Swan Song",
    "removal": "Aura Shards|Erode|Path to Exile|Swords to Plowshares|Witch Enchanter",
    "stack_bounce": "Sink into Stupor",
    "protection": "Boromir, Warden of the Tower|Flare of Fortitude|Flawless Maneuver|Grand Abolisher|Kutzil, Malamet Exemplar|Mother of Runes|The One Ring|Voice of Victory",
    "stax_piece": "Boromir, Warden of the Tower|Containment Priest|Dennick, Pious Apprentice|Drannith Magistrate|Grand Abolisher|Kutzil, Malamet Exemplar|Lavinia, Azorius Renegade|Thalia, Guardian of Thraben|Voice of Victory",
    "tokens": "Adeline, Resplendent Cathar|Aragorn, the Uniter|Forth Eorlingas!|Horn of Gondor|The Queen of Dale|Torens, Fist of the Angels|Voice of Victory",
    "finisher": "Forth Eorlingas!|Greymond, Avacyn's Stalwart|Jetmir, Nexus of Revels|Overwhelming Stampede",
    "combat_payoff": "Aragorn, the Uniter|Beregond of the Guard|Greymond, Avacyn's Stalwart|Heronblade Elite|Jetmir, Nexus of Revels|Kyler, Sigardian Emissary|Noble Hierarch|Samut, Hazoret's Champion|Torens, Fist of the Angels",
    "untap": "Intruder Alarm",
    "trigger_engine": "Aragorn, the Uniter|Beast Whisperer|Chulane, Teller of Tales|Galadriel, Light of Valinor|Kinnan, Bonder Prodigy|Roaming Throne|Torens, Fist of the Angels",
}
# Mana output describes potential production per activation, before costs.
# colours means the range of available colours, not simultaneous output.
MANA = {
    "Avacyn's Pilgrim": ("one", "one_colour", "W", False),
    "Birds of Paradise": ("one", "any_colour", "WUBRG", False),
    "Bloom Tender": ("variable", "multiple_colours", "board colours", True),
    "Delighted Halfling": ("one", "conditional_any", "C or legendary spells: WUBRG", True),
    "Elvish Mystic": ("one", "one_colour", "G", False),
    "Fyndhorn Elves": ("one", "one_colour", "G", False),
    "Heronblade Elite": ("variable", "one_colour", "any one colour, counters", True),
    "Inga and Esika": ("one", "any_colour", "grants ability to creatures; creature spells only", True),
    "Llanowar Elves": ("one", "one_colour", "G", False),
    "Noble Hierarch": ("one", "multiple_colours", "GWU", False),
    "Selvala, Heart of the Wilds": ("variable", "multiple_colours", "greatest power; costs G", True),
}
KEY = {"Aragorn, the Uniter", "Intruder Alarm"}

