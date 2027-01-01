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
PARTIAL = {"Steel Hellkite": "Opponent permanents have no exact printed mana value in the abstract B3 model.",
           "Invasion of Tarkir": "Battle attacks use a conservative unblocked proxy; opponent blockers are abstract.",
           "Astral Dragon": "Only own noncreature permanents are considered as copy targets.",
           "Mystic Remora": "Opponent cast events use B3 action categories, with incomplete spell-type information.",
           "Rhystic Study": "Opponent cast events use B3 action categories.",
           "Deflecting Swat": "Redirect target selection depends on abstract removal scope.",
           "Sarkhan, Soul Aflame": "Copy and simultaneous trigger ordering need further targeted review."}


def write():
    cards = json.loads((HERE / "oracle.json").read_text())
    with (HERE / "card_review.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["card", "type", "review", "status", "limitation"])
        writer.writeheader()
        for n, d in cards.items():
            land = n in MODAL or n in BASICS or n in DUALS
            review = SPECIAL.get(n, "land face, mana, entry and activation" if land else
                                 "cost, targets, timing, resolution and zone changes")
            writer.writerow(dict(card=n, type=d["type_line"], review=review,
                                 status="partial" if n in PARTIAL else "review_required",
                                 limitation=PARTIAL.get(n, "")))


if __name__ == "__main__":
    write()
