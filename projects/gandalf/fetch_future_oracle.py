"""Fetch missing future-pool Oracle records without changing the active snapshot."""
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from .pool_review import HERE, data
from .fetch_oracle import FIELDS
from .future_pool import ALIASES


def main():
    known = data()
    path = HERE / "future_oracle.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    known.update({k.split(" // ")[0]: v for k,v in saved.items()})
    for submitted in (HERE / "future_testpool.txt").read_text().splitlines():
        name = ALIASES.get(submitted, submitted)
        if name in known:
            continue
        req = Request("https://api.scryfall.com/cards/named?" + urlencode({"exact": name}),
                      headers={"User-Agent": "MTGDecktester/1.0", "Accept": "application/json"})
        with urlopen(req, timeout=30) as response:
            card = json.load(response)
        saved[card["name"]] = {k: card[k] for k in FIELDS if k in card}
        path.write_text(json.dumps(saved, ensure_ascii=False, indent=2)+"\n")
        time.sleep(.15)


if __name__ == "__main__":
    main()
