"""Primary roles for the submitted Gandalf list, with secondary roles where useful."""
import csv
from .audit import HERE, oracle

GROUPS = {
    "Mana/Ramp": ["Arcane Signet", "Fellwar Stone", "Izzet Signet", "Relic of Legends", "Sol Ring",
                  "Talisman of Conviction", "Talisman of Creativity", "Talisman of Progress", "Three Tree City",
                  "Jeska's Will", "Big Score", "Unexpected Windfall", "Storm-Kiln Artist"],
    "Karten/Selektion": ["Archmage Emeritus", "Archmage of Runes", "Azami, Lady of Scrolls",
                         "Distant Melody", "Frantic Search", "Harmonized Crescendo", "Jori En, Ruin Diver",
                         "Kitsa, Otterball Elite", "Mystical Tutor", "Niv-Mizzet, Parun", "Spellseeker",
                         "Stock Up", "Sea Gate Restoration", "Valakut Awakening", "Ashling, Rekindled"],
    "Interaktion": ["An Offer You Can't Refuse", "Arcane Denial", "Blasphemous Act", "Deflecting Swat",
                    "Flame of Anor", "Mana Drain", "Mana Sculpt", "Olórin's Searing Light", "Path to Exile",
                    "Raise the Palisade", "Sink into Stupor", "Swan Song", "Swords to Plowshares",
                    "Urza's Ruinous Blast"],
    "Synergie/Angriff": ["Adeliz, the Cinder Wind", "Alania, Divergent Storm", "Balmor, Battlemage Captain",
                         "Gale, Waterdeep Prodigy", "Gandalf, Goblins' Bane", "Glamdring, Foe-hammer",
                         "Gogo, Master of Mimicry", "Harmonic Prodigy", "Improvisation Capstone",
                         "Double Vision", "Jeskai Ascendancy", "Kaza, Roil Chaser", "Mizzix's Mastery",
                         "Roaming Throne", "Ral, Monsoon Mage", "Samut, Tyrant of Naktamun",
                         "The Emperor of Palamecia", "Thousand-Year Storm", "Veyran, Voice of Duality",
                         "Vivi Ornitier", "Vraska, Soul of Stone", "Wizard's Staff"],
    "Commander": ["Gandalf, Party Guest"],
}

def generate():
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    from tools.deck_project import read_deck
    zones = read_deck(HERE / "deck.txt")
    cards = oracle()
    roles = {name: role for role, names in GROUPS.items() for name in names}
    rows = []
    for zone in ("Commander", "Maindeck", "Testboard"):
        for n in zones[zone]:
            d = cards[n]
            typ = d["type_line"].split(" // ")[0]
            role = roles.get(n, "Land" if "Land" in typ else
                             "Testboard" if zone == "Testboard" else "UNREVIEWED")
            rows.append(dict(card=n, zone=zone, primary_role=role, mana_value=d["cmc"],
                             modal_land=n in ("Sea Gate Restoration", "Sink into Stupor", "Valakut Awakening")))
    with (HERE / "roles.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    from collections import Counter
    return Counter(r["primary_role"] for r in rows if r["zone"] != "Testboard")

if __name__ == "__main__":
    print(generate())
