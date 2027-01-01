"""Refresh the submitted Oracle snapshot from Scryfall."""
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

HERE = Path(__file__).resolve().parent
FIELDS = ("name", "oracle_id", "mana_cost", "cmc", "type_line", "oracle_text",
          "color_identity", "colors", "power", "toughness", "keywords",
          "layout", "card_faces", "legalities", "produced_mana")


def main():
    names = list(dict.fromkeys(line.split(" ", 1)[1].strip()
                               for line in (HERE / "baseline.txt").read_text().splitlines()
                               if line.strip()))
    cards, errors = {}, {}
    for name in names:
        url = "https://api.scryfall.com/cards/named?" + urlencode({"exact": name})
        req = Request(url, headers={"User-Agent": "MTGDecktester/1.0", "Accept": "application/json"})
        try:
            with urlopen(req, timeout=30) as response:
                card = json.load(response)
            cards[name] = {key: card[key] for key in FIELDS if key in card}
        except (HTTPError, OSError, ValueError) as exc:
            errors[name] = str(exc)
        time.sleep(.15)
    (HERE / "oracle.json").write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
    print("Fetched:", len(cards), "Errors:", json.dumps(errors, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
