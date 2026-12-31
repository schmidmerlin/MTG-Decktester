"""Inventory future suggestions without changing the active exploration pool."""
import csv
import json
from .pool_review import HERE, data, zones, GC, FAST_GC

ALIASES = {"Sakashima, the Impostor": "Sakashima the Impostor",
           "Rasputin the Oneiromancer": "Rasputin, the Oneiromancer"}


def rows():
    d = data()
    d.update({k.split(" // ")[0]: v for k,v in
              json.loads((HERE / "future_oracle.json").read_text()).items()})
    z = zones()
    main = set(z["Commander"] + z["Maindeck"])
    side = set(z["Testboard"])
    foreign = set((HERE / "foreign_reference.txt").read_text().splitlines())
    result = []
    for submitted in (HERE / "future_testpool.txt").read_text().splitlines():
        name = ALIASES.get(submitted, submitted)
        card = d[name]
        origin = "main" if name in main else "sideboard" if name in side else "foreign" if name in foreign else "new"
        identity = set(card["color_identity"])
        result.append(dict(submitted=submitted, card=name, origin=origin,
            identity="".join(card["color_identity"]), commander_legal=card["legalities"]["commander"],
            in_jeskai=identity <= set("WUR"), gc=name in GC, permanent_fast_gc=name in FAST_GC,
            type_line=card["type_line"], oracle_id=card["oracle_id"], status="future_unverified"))
    return result


def main():
    r = rows()
    with (HERE / "future_pool_inventory.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(r[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(r)
    print(f"{len(r)} future candidates recorded")


if __name__ == "__main__":
    main()
