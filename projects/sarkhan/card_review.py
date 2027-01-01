"""Generate a per-card review checklist from the submitted Oracle snapshot.

A passing generic entry test is not a card approval.
"""
import csv
import json
from .audit import HERE
from .mana import MODAL, BASICS, DUALS

SPECIAL = {
    "Sarkhan, Soul Aflame": "copy duration, name, tax, lost abilities",
    "Sarkhan, Dragon Ascendant": "behold, repeated counters, temporary Dragon",
    "Draconic Visitor": "artifact replacement, mandatory loops",
    "Ganax, Astral Hunter": "self entry, other Dragons, Visitor loop",
    "Roaming Throne": "chosen type, additional triggers, ward",
    "Astral Dragon": "noncreature target, copied abilities, 3/3 characteristics",
    "Reflections of Littjara": "copy spell before original, legend rule",
    "Molten Echoes": "nontoken entry, haste, exile next end step",
    "Invasion of Tarkir": "reveal, protector, attack, defeat, transformed cast",
    "Steel Hellkite": "combat damage, X activation, mana values",
    "Goldlust Triad": "myriad targets, token cleanup, combat damage",
    "Scourge of the Throne": "dethrone, first attack, additional combat",
    "Dragonhawk, Fate's Tempest": "exile permission, delayed damage, multiple triggers",
    "The Fire Crystal": "continuous haste, temporary copy sacrifice",
    "Mystic Remora": "cumulative upkeep, opponent payment",
    "Rhystic Study": "opponent cast and payment windows",
    "Kozilek's Unsealing": "mana value on cast, Spawn, draw",
    "Kindred Discovery": "Dragon entry and attack only",
    "Desolation of Smaug": "non-Dragon damage, Dragon-only mana",
    "Magda, Brazen Outlaw": "tap trigger, five Treasure tutor to battlefield",
    "Terror of the Peaks": "entry damage, target tax",
    "Twinflame Tyrant": "damage replacement",
    "Utvara Hellkite": "attack triggers and tokens",
    "Sarkhan, Soul Aflame": "copy duration, name, tax, lost abilities",
}
PARTIAL = {"Steel Hellkite": "Independent opponent mana-value integration requires verification; see STEEL_INTERFACE.md.",
           "Invasion of Tarkir": "Battle policy redirects only when no legal blocker is available; see VALIDATION.md.",
           "Astral Dragon": "Only own noncreature permanents are considered as copy targets.",
           "Mystic Remora": "Opponent cast events use B3 action categories, with incomplete spell-type information.",
           "Rhystic Study": "Opponent cast events use B3 action categories.",
           "Deflecting Swat": "Redirect target selection depends on abstract removal scope.",
           "Sarkhan, Soul Aflame": "Copy and simultaneous trigger ordering need further targeted review."}


# These references cover specific paths only. They never grant full approval.
EVIDENCE = {
    "Sarkhan, Soul Aflame": "test_pilot_path.PilotPathTest.test_cast_commander_and_dragon",
    "Ganax, Astral Hunter": "test_card_interactions.CardInteractions.test_reflections_copies_creature_spell",
    "Draconic Visitor": "test_card_interactions.CardInteractions.test_ganax_visitor_mandatory_loop_is_detected",
    "Dragon Tempest": "test_card_interactions.CardInteractions.test_tempest_and_scourge_damage",
    "Twinflame Tyrant": "test_card_interactions.CardInteractions.test_twinflame_doubles_damage",
    "Reflections of Littjara": "test_card_interactions.CardInteractions.test_reflections_copies_creature_spell",
    "Molten Echoes": "test_card_interactions.CardInteractions.test_molten_echoes_only_copies_nontokens",
    "Magda, Brazen Outlaw": "test_card_interactions.CardInteractions.test_magda_tutor_moves_card_to_battlefield",
    "Dragonhawk, Fate's Tempest": "test_card_interactions.CardInteractions.test_dragonhawk_exile_and_end_damage_scheduled",
    "Roaming Throne": "test_card_interactions.CardInteractions.test_throne_adds_dragon_trigger",
    "Invasion of Tarkir": "test_card_interactions.CardInteractions.test_invasion_entry_reveals_dragons",
    "Steel Hellkite": "test_card_interactions.CardInteractions.test_steel_hellkite_uses_modeled_mana_values",
    "Frostcliff Siege": "test_card_interactions.CardInteractions.test_siege_continuous_bonus_on_later_creature",
    "Kozilek's Unsealing": "test_card_interactions.CardInteractions.test_kozilek_cast_creates_mana_spawn",
    "Ancient Copper Dragon": "test_card_interactions.CardInteractions.test_ancient_copper_combat_damage_creates_treasures",
    "Ancient Silver Dragon": "test_card_interactions.CardInteractions.test_ancient_silver_draws_and_removes_hand_limit",
    "Iymrith, Desert Doom": "test_card_interactions.CardInteractions.test_iymrith_refills_to_three",
    "Goldspan Dragon": "test_card_interactions.CardInteractions.test_goldspan_attack_creates_treasure",
    "Utvara Hellkite": "test_card_interactions.CardInteractions.test_utvara_attack_creates_dragon",
    "Scourge of the Throne": "test_card_interactions.CardInteractions.test_scourge_extra_combat_only_first_attack",
    "Sarkhan, Dragon Ascendant": "test_card_interactions.CardInteractions.test_sarkhan_ascendant_grows_when_dragon_enters",
    "Kindred Discovery": "test_card_interactions.CardInteractions.test_kindred_draws_on_entry_and_attack",
    "Maelstrom of the Spirit Dragon": "test_card_interactions.CardInteractions.test_maelstrom_tutors_to_hand",
    "Haven of the Spirit Dragon": "test_card_interactions.CardInteractions.test_haven_returns_dragon_from_graveyard",
    "Fiery Islet": "test_card_interactions.CardInteractions.test_fiery_islet_draws",
    "Blasphemous Act": "test_card_interactions.CardInteractions.test_blasphemous_act_hits_both_sides",
}

for _name in ("Arcane Signet", "Sol Ring", "Talisman of Creativity", "Fellwar Stone",
              "Carnelian Orb of Dragonkind", "Dragonlord's Servant", "Dragonspeaker Shaman",
              "Ruby Medallion", "Herald's Horn", "Urza's Incubator"):
    EVIDENCE[_name] = "test_review_paths.ReviewPaths.test_mana_rocks_and_reducers"
for _name, _test in {
    "Bonehoard Dracosaur": "test_bonehoard_upkeep_both_card_types",
    "Goldlust Triad": "test_combat_damage_rewards_use_actual_recipient",
    "Cavern-Hoard Dragon": "test_combat_damage_rewards_use_actual_recipient",
    "Hellkite Tyrant": "test_combat_damage_rewards_use_actual_recipient",
    "Parapet Thrasher": "test_parapet_modes_not_repeated",
    "Shadowspear": "test_shadowspear_equip_pays_once_and_grants_toughness",
    "Terror of Mount Velus": "test_terror_of_mount_velus_grants_double_strike",
    "Terror of the Peaks": "test_terror_of_the_peaks_entry_damage",
    "The Fire Crystal": "test_fire_crystal_grants_haste_to_later_creatures",
    "Smaug the Magnificent": "test_smaug_attack_trigger_does_not_require_player_damage",
}.items():
    EVIDENCE[_name] = "test_review_paths.ReviewPaths." + _test
EVIDENCE["Izzet Signet"] = "test_pilot_path.PilotPathTest.test_signet_payment_on_table"
EVIDENCE["Scourge of Valkas"] = "test_card_interactions.CardInteractions.test_tempest_and_scourge_damage"


def write():
    cards = json.loads((HERE / "oracle.json").read_text())
    with (HERE / "card_review.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["card", "type", "review", "status", "limitation", "test_reference"])
        writer.writeheader()
        for n, d in cards.items():
            land = n in MODAL or n in BASICS or n in DUALS
            review = SPECIAL.get(n, "land face, mana, entry and activation" if land else
                                 "cost, targets, timing, resolution and zone changes")
            reference = EVIDENCE.get(n, "")
            if not reference and land:
                reference = "test_spell_paths.SpellPaths.test_all_land_faces_can_enter"
            elif not reference and {"Instant", "Sorcery"} & set(d["type_line"].split(" // ")[0].split()):
                reference = ("test_spell_paths.SpellPaths.test_counter_cards_pay_and_leave_hand"
                             if n in {"Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                                      "Stubborn Denial", "Strix Serenade", "Wash Away"}
                             else "test_spell_paths.SpellPaths.test_main_spells_resolve"
                             if n in {"Blasphemous Act", "Desolation of Smaug", "Valakut Awakening",
                                      "Sea Gate Restoration", "Jeska's Will", "Vandalblast",
                                      "Cyclonic Rift", "Shatterskull Smashing", "Rapid Hybridization",
                                      "Reality Shift", "Resculpt", "Sink into Stupor"} else "")
            writer.writerow(dict(card=n, type=d["type_line"], review=review,
                                 status="partial" if n in PARTIAL else "path_tested" if reference else "review_required",
                                 limitation=PARTIAL.get(n, ""), test_reference=reference))


if __name__ == "__main__":
    write()
