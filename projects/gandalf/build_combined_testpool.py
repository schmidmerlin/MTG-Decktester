"""Build the combined Gandalf candidate pool without changing the deck or running games."""
import json
from urllib.parse import quote_plus
from .audit import HERE
from .run_fixed_baseline import reference

REVIEWED = [
    "Sakashima the Impostor","Mana Drain","Fierce Guardianship","Intuition",
    "Expressive Iteration","World at War","Unexpected Windfall","Sol Ring",
    "Double Vision","Talisman of Conviction","Mnemonic Deluge","Inspired Ultimatum",
    "Dragonstorm","Whirlwind of Thought","Approach of the Second Sun",
]
SELECTED = ["Murmuring Mystic","Surge to Victory","Storm-Kiln Artist"]
INTERACTION = ["Cyclonic Rift","Fierce Guardianship","Farewell","Mana Drain","Winds of Abandon"]
GC = {"Mana Drain","Fierce Guardianship","Intuition","Cyclonic Rift","Farewell"}


def build():
    old=json.loads((HERE/"fixed_swap_reference.json").read_text())
    active=json.loads((HERE/"throughput_pool_active.json").read_text())
    main=set(reference())
    sources={}
    for label,names in [
        ("Previous remaining pool",old["remaining_pool"]),
        ("Previous active pool",[r["card"] for r in active["active"]]),
        ("Reviewed historical candidates",REVIEWED),
        ("Selected value candidates",SELECTED),
        ("Selected interaction candidates",INTERACTION)]:
        for n in names:
            sources.setdefault(n,[]).append(label)
    cards=[dict(card=n,game_changer=n in GC,sources=sources[n],
                scryfall="https://scryfall.com/search?q="+quote_plus('!"'+n+'"'))
           for n in sources if n not in main]
    return dict(status="candidate pool only",reference="fixed-four-b3-n1000 / fixed-four-b4-n600",
                notes=["No deck changes or simulations authorised by this pool.",
                       "GC status follows the December 14, 2026 Wizards list.",
                       "Validate unimplemented card paths before any simulation.",
                       "Explicit cut protection remains in cut_protection.json."],
                already_in_main=[n for n in sources if n in main],cards=cards)


def write():
    pool=build()
    (HERE/"combined_testpool.json").write_text(json.dumps(pool,indent=2,ensure_ascii=False)+"\n")
    lines=["# Gandalf combined test pool","",
           "Candidate pool only. The main deck remains unchanged.","",
           "| Card | GC |","|---|---|"]
    for r in sorted(pool["cards"],key=lambda r:r["card"].casefold()):
        lines.append(f'| [{r["card"]}]({r["scryfall"]}) | {"Yes" if r["game_changer"] else "No"} |')
    lines += ["","Already in the main deck and excluded from the candidate list: "
              +", ".join(pool["already_in_main"])+".","",
              "Cut protection remains in cut_protection.json. Validate new card paths before simulations."]
    (HERE/"COMBINED_TESTPOOL.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    write()
