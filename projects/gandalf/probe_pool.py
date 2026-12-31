"""Find broken basic game paths. A passing probe is not behavioral approval."""
import csv
from .pool_review import inventory, data
from .tests.test_card_paths import fixture
from .rules import GANDALF, spell_type
from .spell_policy import COUNTERS


def probe(name):
    t = fixture()
    t.data.update(data())
    t.counter_development = lambda *a: False
    t.put(GANDALF)
    t.put("Balmor, Battlemage Captain")
    for i in range(1, 4):
        t.add(i, "unit", 5, 5)
        t.players[i].stock = 5
        t.players[i].lands = 3
    typ = set(spell_type(t.data[name]).split())
    if "Land" in typ:
        ok = t.play_land_face(name, pay_life=True, chosen_type="Wizard")
    elif name in COUNTERS:
        t.hand = [name]
        ok = t.answer(0, "counter", "spell")
    elif name == "Deflecting Swat":
        t.hand = [name]
        ok = t.intercept(1, "removal", [t.units(0)[0]])
    elif typ & {"Instant", "Sorcery"}:
        if name in ("Savage Beating", "Great Train Heist"):
            t.phase, t.active = "combat", 0
        t.hand = [name, "Island"]
        ok = t.cast_from_hand(name, free=True)
        if ok:
            t.resolve_gandalf_triggers()
            ok = any(e["event"] == "resolution" and e.get("card") == name
                     and e.get("success") for e in t.log)
    else:
        t.hand = [name]
        ok = t.cast_permanent(name)
        if ok:
            t.resolve_gandalf_triggers()
            ok = any(t.permanent_name(p) == name for p in t.pieces(0))
    return bool(ok)


def main():
    from .audit import HERE
    rows = []
    for r in inventory():
        if r["original_main"] or not r["eligible"]:
            continue
        n = r["card"]
        try:
            ok = probe(n)
            result, error = ("basic_path_pass" if ok else "basic_path_failed"), ""
        except Exception as e:
            result, error = "exception", type(e).__name__ + ": " + str(e)
        rows.append(dict(card=n, result=result, error=error,
                         behavioral_approval="not_reviewed"))
    with (HERE / "pool_path_probe.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(dict(Counter(r["result"] for r in rows)))


if __name__ == "__main__":
    main()
