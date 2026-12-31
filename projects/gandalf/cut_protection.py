"""Current Gandalf cut protection for future nonland swap selection."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICY = HERE / "cut_protection.json"
EXPLICIT_CUTS = {"Urza's Ruinous Blast", "Fellwar Stone", "Mana Sculpt"}


def build_policy():
    base=HERE.parents[1]/"docs/reports/gandalf"
    def read(path):
        with path.open(newline="") as f:
            return {r["card"]:r for r in csv.DictReader(f)}
    b3=read(base/"fixed-four-b3-n1000/cards.csv")
    b4=read(base/"fixed-four-b4-n600/cards.csv")
    if b3.keys()!=b4.keys(): raise ValueError("Decks differ")
    names=[n for n,r in b3.items() if r["origin"]!="Commander"
           and "Land" not in r["category"] and r["drawn_rank"] and b4[n]["drawn_rank"]]
    def ranks(rows):
        values=sorted((float(rows[n]["drawn_wr"]) for n in names),reverse=True)
        return {n:1+values.index(float(rows[n]["drawn_wr"])) for n in names}
    a,b=ranks(b3),ranks(b4)
    interaction=set(json.loads((HERE/"fixed_swap_reference.json").read_text())
                    ["proposed_protected_interaction"]) & set(b3)
    # Explicit cut nominations override all protection reasons.
    interaction -= EXPLICIT_CUTS
    cards={}
    for n in sorted(names):
        if n in EXPLICIT_CUTS:
            continue
        reasons=[]
        if b[n]<a[n]:reasons.append("B4 Drawn rank improved")
        if b[n]<=30:reasons.append("B4 nonland Drawn top 30")
        if n in interaction:reasons.append("Existing interaction protection")
        if reasons:cards[n]=dict(b3_rank=a[n],b4_rank=b[n],reasons=reasons)
    return dict(scope="Gandalf fixed four-swap reference; future cut selection",
        sources=["fixed-four-b3-n1000","fixed-four-b4-n600"],
        rule="Exclude lands and modal lands; competition ranks, ties included. Protect improved B4 ranks, B4 top 30, and existing protected interaction except explicit cut nominations.",
        explicit_cuts=sorted(EXPLICIT_CUTS),ranked_nonlands=len(names),protected=cards)


def eligible_cuts(main):
    """Return nonland cut candidates after applying the saved protection."""
    from .pool_review import data
    from .rules import spell_type
    d=data()
    d.update(json.loads((HERE/"throughput_oracle.json").read_text()))
    protected=json.loads(POLICY.read_text())["protected"]
    return [n for n in main if n not in protected
            and "Land" not in d[n]["type_line"] and "Land" not in spell_type(d[n]).split()]


if __name__=="__main__":
    print(json.dumps(build_policy(),indent=2)+"\n",end="")
