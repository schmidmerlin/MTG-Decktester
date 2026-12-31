"""Confirmed Gandalf v3, B3 N1000 fixed baseline. No swaps are executed."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .audit import HERE, ROOT
from .run_confirmed_v2 import base
from .pool_review import legal_deck
from .alpha_pilot import AlphaPilot
from .land_pilot import MODAL_LANDS
from .rules import spell_type
from . import run_sequential_v3 as sim

SWAPS={"Talisman of Creativity":"Expropriate","Talisman of Progress":"Inspired Ultimatum"}
SEED=33000000

def main_deck():
    old=base()
    assert set(SWAPS)<=set(old) and not set(SWAPS.values()) & set(old)
    deck=[SWAPS.get(n,n) for n in old]
    assert legal_deck(deck)
    return deck

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--execute",action="store_true")
    p.add_argument("--out",type=Path,default=HERE/"results/confirmed-v3-b3-n1000")
    a=p.parse_args()
    deck=main_deck()
    folder=HERE/"confirmed_v3"
    text="[Commander]\n1 Gandalf, Party Guest\n\n[Maindeck]\n"+"".join("1 "+n+"\n" for n in deck)+"\n[Testboard]\n"
    (folder/"deck.txt").write_text(text)
    (folder/"manifest.json").write_text(json.dumps(dict(version="confirmed_v3",parent="confirmed_v2",
        confirmed_swaps=SWAPS,protected=["Arcane Signet"],
        deck_sha256=hashlib.sha256(text.encode()).hexdigest()),indent=2)+"\n")
    if not a.execute:
        print(json.dumps(dict(bracket="B3",games=1000,seed=SEED,swaps=SWAPS),indent=2));return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+["Gandalf, Party Guest"],[
        "projects/gandalf/pilot_validation.json","projects/gandalf/pool_validation.json",
        "projects/gandalf/fixed_baseline_validation.json","projects/gandalf/confirmed_v3/validation.json"])
    if not gate["ready"]:raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    sim.N=1000
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows,metrics=sim.run_arm(pool,a.out,"baseline",deck,SEED)
    # Reuse observations only. No candidate games are scheduled.
    d=AlphaPilot().data
    stats=list(csv.DictReader((a.out/"baseline-cards.csv").open()))
    old_protect=json.loads((HERE/"alpha/cut_protection.json").read_text())
    roles={r["card"]:r["primary_role"] for r in csv.DictReader((HERE/"roles.csv").open())}
    interaction={n for n in deck if roles.get(n)=="Interaktion"} | {
        "Urza's Ruinous Blast","Flame of Anor","Olórin's Searing Light","Raise the Palisade",
        "Path to Exile","Sink into Stupor","Mana Sculpt","Deflecting Swat","Swan Song"}
    # Preserve the previously recorded B4 protection and explicit exceptions.
    protected=(set(old_protect["protected"])-set(old_protect["explicit_cuts"])) | interaction | {"Arcane Signet"}
    eligible=[r for r in stats if r["card"] in deck and r["card"] not in protected
              and r["card"] not in MODAL_LANDS and "Land" not in spell_type(d[r["card"]]).split()
              and int(r["drawn_n"])>=100]
    eligible.sort(key=lambda r:(int(r["drawn_wins"])/int(r["drawn_n"]),-int(r["drawn_n"]),r["card"]))
    pool10=[r["card"] for r in eligible[:10]]
    assert len(pool10)==10
    manifest=dict(version="confirmed_v3",bracket="B3",attempts=1000,seed=SEED,swaps_confirmed=SWAPS,
        deck=deck,metrics={k:metrics[k] for k in ("outcomes","valid","wr")},eligible= len(eligible),protected=sorted(protected & set(deck)),
        ranking_rule="Lowest natural/fetch Drawn WR, N >= 100; exclude lands, modal lands, interaction, Arcane Signet and prior protected cards except recorded cut exceptions.",
        bottom10=pool10,ranked_eligible=eligible,swap_tests_started=False,
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [HERE/"run_confirmed_v3.py",HERE/"run_sequential_v3.py",HERE/"alpha_pilot.py",HERE/"confirmed_v3/validation.json"]})
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(dict(metrics=metrics,bottom10=pool10)),flush=True)

if __name__=="__main__":main()
