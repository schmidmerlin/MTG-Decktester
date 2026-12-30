"""Audit the submitted list without changing its cards or assuming pilot readiness."""
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ALIASES = {"Cadric, Soul Kindred": "Cadric, Soul Kindler"}


def submitted():
    zones = {"Maindeck": [], "Testboard": [], "Commander": [], "Excluded": []}
    zone = "Maindeck"
    for line in (HERE / "submitted.txt").read_text().splitlines():
        if line == "[SIDEBOARD]":
            zone = "Testboard"
        elif line == "[COMMANDER]":
            zone = "Commander"
        elif line.startswith("1 "):
            zones[zone].append(line[2:])
    return zones


def oracle():
    raw = json.loads((HERE / "oracle.json").read_text())
    return {name.split(" // ")[0]: card for name, card in raw.items()}


def audit():
    zones, cards = submitted(), oracle()
    registry = json.loads((ROOT / "tools/card_rules_registry.json").read_text())["cards"]
    pilot_path = HERE / "pilot_validation.json"
    pilot = json.loads(pilot_path.read_text()).get("cards", {}) if pilot_path.exists() else {}
    rows, issues = [], []
    for zone, names in zones.items():
        for name in names:
            canonical = ALIASES.get(name, name)
            data = cards.get(canonical)
            legal = bool(data and data["legalities"]["commander"] == "legal")
            identity = "".join(data["color_identity"]) if data else ""
            in_colors = bool(data and set(identity) <= set("URW"))
            if not data or not legal or not in_colors:
                issues.append(f"{zone}: {name} unresolved or illegal")
            rows.append(dict(zone=zone, submitted=name, canonical=canonical,
                             oracle_name=data["name"] if data else "",
                             oracle_id=data["oracle_id"] if data else "",
                             type_line=data["type_line"] if data else "",
                             mana_value=data["cmc"] if data else "",
                             identity=identity, commander_legal=legal,
                             within_identity=in_colors,
                             shared_registry_entry=canonical in registry,
                             gandalf_game_path="indexed tests" if canonical in pilot else "excluded"))
    if len(zones["Maindeck"]) != 99:
        issues.append(f"Main deck has {len(zones['Maindeck'])} cards; requires 99.")
    duplicates = [n for n, count in Counter(zones["Maindeck"] + zones["Commander"]).items()
                  if count > 1 and n not in ("Island", "Mountain", "Plains")]
    if duplicates:
        issues.append("Duplicate nonbasic names: " + ", ".join(duplicates))
    return zones, rows, issues


if __name__ == "__main__":
    zones, rows, issues = audit()
    with (HERE / "card_registry.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"counts": {k: len(v) for k, v in zones.items()},
                      "issues": issues, "name_corrections_pending": ALIASES}, indent=2))
