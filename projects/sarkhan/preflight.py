"""Check recorded evidence without treating a generic entry test as approval."""
import importlib
import json
import unittest
from .audit import HERE, audit


def resolve_test(reference):
    parts = reference.split(".")
    if len(parts) not in (2, 3) or not parts[0].startswith("test_"):
        return None
    try:
        obj = importlib.import_module("projects.sarkhan.tests." + parts[0])
        for part in parts[1:]:
            obj = getattr(obj, part)
        return obj if callable(obj) else None
    except (ImportError, AttributeError):
        return None


def check():
    result = audit()
    errors = list(result["errors"])
    path = HERE / "pilot_validation.json"
    manifest = json.loads(path.read_text()) if path.exists() else {}
    cards = json.loads((HERE / "oracle.json").read_text())
    evidence = manifest.get("cards", {})
    board = (HERE / "testboard.txt").read_text().splitlines()
    submitted = {line.split(" ", 1)[1] for line in (HERE / "baseline.txt").read_text().splitlines()
                 if line.strip()}
    if len(board) != len(set(board)):
        errors.append("Duplicate testboard cards")
    if submitted.intersection(board):
        errors.append("Main/testboard overlap: " + ", ".join(sorted(submitted.intersection(board))))
    from .testboard_pilot import EXTRA, CURRENT
    pool_data = cards | EXTRA | CURRENT
    for name in board:
        d = pool_data.get(name)
        if not d or d["legalities"]["commander"] != "legal" or set(d["color_identity"]) - set("UR"):
            errors.append("Missing or illegal testboard card: " + name)
    missing = []
    invalid = []
    changed = json.loads((HERE / "current_validation.json").read_text())["cards"]
    for name in set(cards) | set(changed):
        entry = evidence.get(name, {})
        refs = entry.get("tests", [])
        if not refs or not entry.get("game_path") or not entry.get("approved"):
            missing.append(name)
        for ref in refs:
            if resolve_test(ref) is None:
                invalid.append(name + ": " + ref)
    if invalid:
        errors.append("Unresolvable test references: " + "; ".join(invalid))
    if not manifest.get("full_deck_game_path"):
        errors.append("Full-deck pilot game path is not validated")
    steel = manifest.get("steel_model", {})
    if not steel.get("verified") or not resolve_test(steel.get("integration_test", "")):
        errors.append("Independent Steel Hellkite mana-value integration is not verified")
    return {"ready": not errors and not missing, "errors": errors,
            "unvalidated_cards": missing, "cards": result["cards"]}


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["ready"] else 1)
