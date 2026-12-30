"""Refresh the submitted Oracle snapshot from Scryfall.

Run from the repository root with python3 -m projects.gandalf.fetch_oracle.
"""
import json
import ssl
import time
from urllib.request import Request, urlopen
from .audit import HERE, ALIASES, submitted

FIELDS = ("name", "oracle_id", "mana_cost", "cmc", "type_line", "oracle_text",
          "color_identity", "colors", "power", "toughness", "keywords", "layout",
          "card_faces", "legalities", "produced_mana", "loyalty", "rulings_uri")

def main():
    names = [ALIASES.get(n, n) for zone in submitted().values() for n in zone]
    cards = {}
    for i in range(0, len(names), 50):
        payload = json.dumps({"identifiers": [{"name": n} for n in names[i:i + 50]]}).encode()
        req = Request("https://api.scryfall.com/cards/collection", data=payload,
                      headers={"User-Agent": "MTGDecktester/1.0", "Accept": "application/json",
                               "Content-Type": "application/json"})
        with urlopen(req, context=ssl.create_default_context(), timeout=60) as response:
            result = json.load(response)
        if result.get("not_found"):
            raise ValueError(result["not_found"])
        for card in result["data"]:
            cards[card["name"]] = {k: card[k] for k in FIELDS if k in card}
        time.sleep(.15)
    if {n.split(" // ")[0] for n in cards} != set(names):
        raise ValueError("Unexpected returned card names")
    (HERE / "oracle.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")

if __name__ == "__main__":
    main()
