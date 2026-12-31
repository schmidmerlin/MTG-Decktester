"""Register only focused, exercised behavior tests for the exploration pool."""
import json
from .audit import HERE

NEW = {
    "Enlightened Tutor": "test_enlightened_tutor_top_not_hand",
    "Gamble": "test_gamble_discards_at_random_after_search",
    "Intuition": "test_intuition_and_gifts_split_distinct_names",
    "Gifts Ungiven": "test_intuition_and_gifts_split_distinct_names",
    "Helping Hand": "test_helping_hand_tapped_and_illegal_target",
    "Storm of Souls": "test_storm_of_souls_returns_spirits_and_exiles",
    "Timetwister": "test_timetwister_shuffles_before_drawing",
    "Dragonstorm": "test_dragonstorm_puts_dragon_without_cast",
    "Fierce Guardianship": "test_fierce_requires_commander_for_free",
    "Force of Will": "test_force_pitches_other_blue_card",
    "Lotus Petal": "test_lotus_petal_sacrificed_only_when_used",
    "Niv-Mizzet, the Firemind": "test_firemind_draw_triggers_damage",
    "Curiosity": "test_curiosity_attaches_and_draws_on_damage",
    "Brain Freeze": "test_storm_copies_do_not_count_as_casts",
    "Complete the Circuit": "test_circuit_convoke_taps_creature",
    "Dream Halls": "test_dream_halls_requires_shared_color_and_preserves_tax",
    "Underworld Breach": "test_breach_escapes_and_sacrifices",
    "Wheel of Misfortune": "test_wheel_misfortune_lowest_does_not_draw",
}
LEGACY = {
    "Path of the Pyromancer": "test_pyromancer",
    "Wheel of Fortune": "test_wheels", "Tolarian Winds": "test_wheels",
    "Personal Tutor": "test_chart_and_tutors",
    "High Tide": "test_high_tide_and_silence", "Silence": "test_high_tide_and_silence",
    "Great Train Heist": "test_great_train_additional_cost_and_timing",
    "Savage Beating": "test_savage_beating_requires_combat_and_entwine_payment",
    "Emry, Lurker of the Loch": "test_emry_mill_and_affinity",
    "Kwain, Itinerant Meddler": "test_kwain_tithe_and_sculpture",
    "Smothering Tithe": "test_kwain_tithe_and_sculpture",
    "Sygg, Wanderwine Wisdom": "test_sygg_enter_and_transform",
    "Sygg, River Guide": "test_sygg_protection_and_stenn_blink",
    "Massimo, the Magician": "test_massimo_links_and_casts_copy_on_hit",
    "Surge to Victory": "test_surge_and_sundering",
    "Sundering Eruption": "test_surge_and_sundering",
}
EXTENDED = {
    "Flashback": "test_flashback_permission_moves_card_to_exile",
    "Alandra, Sky Dreamer": "test_second_draw_tokens",
    "Minn, Wily Illusionist": "test_second_draw_tokens",
    "Time Warp": "test_extra_turns_are_queued",
    "Time Stretch": "test_extra_turns_are_queued",
    "Nexus of Fate": "test_extra_turns_are_queued",
    "Raff, Weatherlight Stalwart": "test_raff_anthem_and_stenn_discount",
    "Stenn, Paranoid Partisan": "test_raff_anthem_and_stenn_discount",
}

BEHAVIOUR = {
    **{n: "test_fetch_land_targets" for n in ("Bloodstained Mire", "Marsh Flats", "Misty Rainforest",
                                              "Polluted Delta", "Windswept Heath", "Wooded Foothills")},
    **{n: "test_duals_produce_expected_colors" for n in ("Plateau", "Tundra", "Volcanic Island", "Turbulent Shore")},
    "Shivan Reef": "test_shivan_reef_life_and_colorless",
    "Minamo, School at Water's Edge": "test_minamo_untaps_legend",
    "Brainstorm": "test_brainstorm_draws_three_puts_two_back",
    "Windfall": "test_windfall_draw_size",
    "Capture of Jingzhou": "test_extra_turn_spells",
    "Temporal Manipulation": "test_extra_turn_spells",
    "Full Throttle": "test_full_throttle_and_world_at_war",
    "World at War": "test_full_throttle_and_world_at_war",
    "Approach of the Second Sun": "test_approach_second_from_hand_wins",
    "Boros Charm": "test_boros_modes",
    "Inspired Ultimatum": "test_inspired_ultimatum",
    "Insurrection": "test_insurrection_takes_and_returns_creatures",
    "Mnemonic Deluge": "test_mnemonic_deluge_copies",
    "Whirlwind of Thought": "test_whirlwind_draws_on_noncreature_cast",
    "Kykar, Wind's Fury": "test_kykar_and_hermes_create_flying_tokens",
    "Hermes, Overseer of Elpis": "test_kykar_and_hermes_create_flying_tokens",
    "Talrand, Sky Summoner": "test_talrand_cast_trigger",
    "Dovin's Veto": "test_counters_reject_creature_where_required",
    "Counterspell": "test_counterspell_and_baral",
    "Baral, Chief of Compliance": "test_counterspell_and_baral",
    "Akroma's Will": "test_akroma_and_protection",
    "Teferi's Protection": "test_akroma_and_protection",
    "Karn's Temporal Sundering": "test_karn_bounces_and_grants_turn",
    "Multiversal Incursion": "test_multiversal_copies_nonlegendary",
    "Recurring Insight": "test_recurring_insight_uses_largest_opponent_hand",
    "Solve the Equation": "test_solve_and_step_through",
    "Step Through": "test_solve_and_step_through",
    "Taunt from the Rampart": "test_taunt_prevents_blocking",
    "Cadric, Soul Kindler": "test_cadric_copies_another_legend",
    "Gandalf of the Secret Fire": "test_gandalf_secret_fire_suspends_only_opponent_turn",
    "Gandalf the Grey": "test_gandalf_grey_cannot_repeat_modes",
    "Glen Elendra Archmage": "test_glen_persist_returns_with_minus_counter",
    "Krile Baldesion": "test_krile_returns_matching_creature_once",
    "Naru Meha, Master Wizard": "test_naru_copies_spell_on_stack",
    "Alisaie Leveilleur": "test_alisaie_second_spell_discount",
    "Kykar, Zephyr Awakener": "test_kykar_blinks_spellseeker",
    "Narset, Parter of Veils": "test_narset_limits_explicit_opponent_draw_triggers",
    "Niv-Mizzet, Visionary": "test_visionary_hand_limit_restored_on_departure",
    "Venat, Heart of Hydaelyn": "test_hydaelyn_blesses_other_legend",
}


def main():
    cards = {}
    for mapping, file, cls in (
        (NEW, "test_pool_cards.py", "PoolCardPaths"),
        (LEGACY, "test_v1.py", "V1Paths"),
        (EXTENDED, "test_extended.py", "ExtendedPaths"),
        (BEHAVIOUR, "test_pool_behaviour.py", "PoolBehaviour"),
    ):
        for card, method in mapping.items():
            cards[card] = dict(rules=["projects/gandalf/pool_cards.py",
                "projects/gandalf/v1_cards.py", "projects/gandalf/effects.py"],
                tests=[f"projects/gandalf/tests/{file}::{cls}.{method}"])
    (HERE / "pool_validation.json").write_text(json.dumps(
        dict(status="Partial focused behavior evidence", cards=cards),
        indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
