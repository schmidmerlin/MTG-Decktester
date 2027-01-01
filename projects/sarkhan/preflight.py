"""Fail closed until the full submitted deck has executable game-path evidence."""
import json
from .audit import HERE, audit


def check():
    result = audit()
    errors = list(result["errors"])
    manifest_path = HERE / "pilot_validation.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    cards = json.loads((HERE / "oracle.json").read_text())
    evidence = manifest.get("cards", {})
    missing = [name for name in cards if not evidence.get(name, {}).get("tests")
               or not evidence.get(name, {}).get("game_path")]
    if not manifest.get("full_deck_game_path"):
        errors.append("Full-deck pilot game path is not validated")
    return {"ready": not errors and not missing, "errors": errors,
            "unvalidated_cards": missing, "cards": result["cards"]}


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["ready"] else 1)
