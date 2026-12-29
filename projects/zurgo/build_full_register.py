"""Rebuild the per-card review from the committed diagnostic evidence."""
import csv
import json
from collections import Counter
from pathlib import Path
from .review_adapter import submitted

HERE = Path(__file__).parent
# Each group identifies the implemented component and the relevant focused checks.
GROUPS = [
    ("Mobilize und Abgang", "test_mobilize_once_and_end_step_drains;test_simultaneous_zurgo_death_uses_previous_board", [
        'Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory']),
    ("Angriffstokens", "test_attack_card_families;test_endless_foot_assault_triggers_for_each_opponent", [
        'Adeline, Resplendent Cathar', 'Ainok Strike Leader', 'Anim Pakal, Thousandth Moon',
        'General Kreat, the Boltbringer', 'Hero of Bladehold', 'Endless Foot Assault']),
    ("Angriff und Kopien", "test_copies_and_additional_combat;test_caesar_sacrifice_requires_another_creature", [
        'Hammers of Moradin', 'Mardu Siegebreaker', 'Redoubled Stormsinger', "Caesar, Legion's Emperor"]),
    ("Angriff und Zusatzkampf", "test_extra_combat;test_copies_and_additional_combat", ['Aurelia, the Warleader']),
    ("Angriffsschaden und Leben", "test_arabella_attack_and_recon_window", ['Arabella, Abandoned Doll']),
    ("Angriff und Soldaten", "test_myrel_voice_and_delney_restrictions", ['Myrel, Shield of Argive']),
    ("Triggervervielfachung", "test_attack_multipliers_and_firebender;test_myrel_voice_and_delney_restrictions;test_jeskai_upkeep_and_mardu_default", [
        'Isshin, Two Heavens as One', 'Delney, Streetwise Lookout', 'Windcrag Siege']),
    ("Transformation und Loyalität", "test_ajani_multiple_cats_one_transform_trigger;test_elspeth_and_ajani_loyalty;test_sephiroth_four_deaths_transform", [
        'Ajani, Nacatl Pariah // Ajani, Nacatl Avenger', 'Elspeth, Storm Slayer',
        'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel']),
    ("Eintritt und Token-Effekte", "test_token_entry_death_engines;test_mondrak_doubles_tokens_and_protects;test_purphoros_devotion_and_pump", [
        'Belladonna Took', 'Elas il-Kor, Sadistic Pilgrim', "Warleader's Call",
        'Mondrak, Glory Dominus', 'Purphoros, God of the Forge', 'Mayhem Devil', 'Pitiless Plunderer']),
    ("Schadens- und Tokenereignisse", "test_grim_hireling_treasures_and_removal;test_face_breaker_and_scry_outlet;test_ocelot_city_blessing_copies_tokens", [
        'Grim Hireling', 'Professional Face-Breaker', 'Ocelot Pride']),
    ("Angriffsauslöser und Kampfphase", "test_attack_multipliers_and_firebender;test_firebending_and_attack_triggers;test_squad_and_gallery", [
        'Firebender Ascension', "Dollmaker's Shop // Porcelain Gallery"]),
    ("Opfer und Mana", "test_outlet_variants_pay_their_costs;test_altar_payment_consumes_real_creature;test_sacrifice_response_and_ainok_protection", [
        "Ashnod's Altar", 'Phyrexian Altar', 'Warren Soultrader', 'Goblin Bombardment', 'Viscera Seer']),
    ("Opfer und Proliferation", "test_yawgmoth_and_proliferate", ['Yawgmoth, Thran Physician']),
    ("Statische Effekte und Kampf", "test_static_keywords_and_equipment;test_skullclamp_death;test_martyr_uses_sacrifice_at_block_window;test_arabella_attack_and_recon_window", [
        'Dolmen Gate', 'Rising of the Day', 'Lightning Greaves', 'Skullclamp', 'Reconnaissance', "Martyr's Cause"]),
    ("Gegnerische Ereignisse", "test_esper_and_charismatic_events", ['Esper Sentinel', 'Charismatic Conqueror']),
    ("Gezieltes Entfernen", "test_dire_tactics_and_despark_targets;test_both_profiles_use_real_removal_costs;test_all_submitted_cards_resolve", [
        'Anguished Unmaking', 'Swords to Plowshares', 'Path to Exile', 'Dire Tactics', 'Despark', 'Fell the Profane // Fell Mire']),
    ("Schutz und Umleitung", "test_boros_and_clever_protection_differ;test_response_modes_and_convoke;test_teferi_and_life_lock_expire;test_malfunction_redirect_does_not_destroy_original", [
        'Boros Charm', 'Clever Concealment', 'Deflecting Swat', 'Flawless Maneuver',
        'Teferi\'s Protection', 'Untimely Malfunction', 'Malakir Rebirth // Malakir Mire', 'Grand Crescendo']),
    ("Mana-Artefakte", "test_mana_artifacts_and_life_cost;test_altar_payment_consumes_real_creature", [
        'Arcane Signet', 'Sol Ring', 'Talisman of Conviction', 'Talisman of Hierarchy']),
]

LIMITS = {
    "Mobilize und Abgang": "Triggerreihenfolge wird deterministisch gewählt.",
    "Angriffstokens": "Verteidigerwahl und Triggerreihenfolge folgen der Pilotheuristik.",
    "Angriff und Kopien": "Kopien und Legendenwahl folgen der Pilotheuristik.",
    "Angriff und Zusatzkampf": "Mehrere zusätzliche Kampfphasen verwenden eine feste Reihenfolge.",
    "Angriffsschaden und Leben": "Schadensschutz gegnerischer Permanents bleibt abstrahiert.",
    "Angriff und Soldaten": "Gegnerische Aktivierungen werden nur im Profilmodell erfasst.",
    "Triggervervielfachung": "Trigger werden deterministisch angeordnet.",
    "Transformation und Loyalität": "Gegnerische Angriffe auf Planeswalker fehlen im Lab-Modell.",
    "Eintritt und Token-Effekte": "Zielwahl und Schadensquellen bleiben heuristisch.",
    "Schadens- und Tokenereignisse": "Die Auswahl verwendbarer Ressourcen folgt festen Heuristiken.",
    "Angriffsauslöser und Kampfphase": "Kopierziele und Reihenfolge werden heuristisch gewählt.",
    "Opfer und Mana": "Der Pilot nutzt vorwiegend entbehrliche Spielsteine.",
    "Opfer und Proliferation": "Proliferation wählt eigene bleibende Karten aus.",
    "Statische Effekte und Kampf": "Kampfentscheidungen und Schutzfenster sind abstrahiert.",
    "Gegnerische Ereignisse": "Gegnerische Zauber und Eintrittsentscheidungen sind Profilannahmen.",
    "Gezieltes Entfernen": "Zielwahl und gegnerische Schutzantworten sind abstrahiert.",
    "Schutz und Umleitung": "Keine vollständige Prioritätsrunde für alle gegnerischen Fähigkeiten.",
    "Mana-Artefakte": "Manaauswahl folgt einer deterministischen Zahlungsheuristik.",
    "Landspiel, Eintritt und Mana": "Gegnerische Landfarben für Exotic Orchard sind Profilannahmen.",
}

def main():
    data, zones = submitted()
    games = json.loads((HERE / 'full_diagnostic_evidence.json').read_text())['games']
    casts, lands, triggers = Counter(), Counter(), Counter()
    for g in games:
        casts.update(g['casts'])
        lands.update(g['lands'])
        triggers.update(g['triggers'])
    mapping = {}
    for component, tests, names in GROUPS:
        for n in names:
            if n in mapping:
                raise ValueError('Duplicate: ' + n)
            mapping[n] = component, tests
    names = list(dict.fromkeys(zones['Commander'] + zones['Maindeck']))
    fields = ['card', 'component', 'focused_tests', 'diagnostic_casts', 'diagnostic_lands',
              'diagnostic_triggers', 'remaining']
    with (HERE / 'full_card_review.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for name in names:
            land = 'Land' in data[name]['type_line'].split(' // ')[0]
            if name in mapping:
                component, tests = mapping[name]
            elif land:
                component = 'Landspiel, Eintritt und Mana'
                tests = 'test_each_submitted_land_in_full_table;test_conditional_and_pool;test_fetch_targets_and_shock'
                if name in ('Eiganjo, Seat of the Empire', 'Sokenzan, Crucible of Defiance'):
                    tests += ';test_eiganjo_and_sokenzan_channel'
                if name in ('Minas Tirith', "Shizo, Death's Storehouse"):
                    tests += ';test_utility_lands_require_their_conditions'
            else:
                raise ValueError('Missing component: ' + name)
            aliases = [name, name.split(' // ')[0]]
            writer.writerow(dict(card=name, component=component, focused_tests=tests,
                diagnostic_casts=casts[name], diagnostic_lands=lands[name],
                diagnostic_triggers=sum(triggers[a] for a in set(aliases)),
                remaining=LIMITS[component]))

if __name__ == '__main__':
    main()
