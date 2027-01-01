"""Report all submitted cards using compatible B3 game events."""
import argparse
import csv
import json
import math
from collections import Counter
from html import escape
from pathlib import Path
from .audit import HERE

COMMANDER = "Sarkhan, Soul Aflame"
METRICS = ("drawn", "played", "t4", "tutored", "overall")


RAMP = {"Arcane Signet", "Sol Ring", "Izzet Signet", "Talisman of Creativity",
        "Fellwar Stone", "Carnelian Orb of Dragonkind", "Ruby Medallion",
        "Urza's Incubator", "Herald's Horn", "Dragonlord's Servant",
        "Dragonspeaker Shaman", "The Fire Crystal", "Jeska's Will"}
INTERACTION = {"An Offer You Can't Refuse", "Arcane Denial", "Counterspell", "Cyclonic Rift",
               "Deflecting Swat", "Rapid Hybridization", "Reality Shift", "Resculpt",
               "Strix Serenade", "Stubborn Denial", "Sink into Stupor", "Wash Away",
               "Blasphemous Act", "Vandalblast", "Shatterskull Smashing"}


def category(name, data):
    if name == COMMANDER:
        return "Commander"
    if "Land" in data["type_line"].split(" // ")[0].split():
        return "Land"
    if name in RAMP:
        return "Mana/Ramp"
    if name in INTERACTION:
        return "Interaktion/Schutz"
    if "Creature" in data["type_line"].split(" // ")[0].split():
        return "Kreaturen"
    return "Utility"


def add_metric(row, key, n, wins):
    row[key + "_n"], row[key + "_wins"] = n, wins
    if not n:
        row.update({key + suffix: None for suffix in ("_wr", "_lo", "_hi")})
        return
    p, z = wins / n, 1.959963984540054
    center = (p + z*z/(2*n))/(1 + z*z/n)
    margin = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/(1 + z*z/n)
    row.update({key + "_wr": 100*p, key + "_lo": 100*max(0, center-margin),
                key + "_hi": 100*min(1, center+margin)})


def aggregate(games):
    names = [line.split(" ", 1)[1] for line in (HERE/"baseline.txt").read_text().splitlines()
             if line.strip() for _ in range(int(line.split(" ", 1)[0]))]
    oracle = json.loads((HERE/"oracle.json").read_text())
    rows = {n: {"card": n, "copies": names.count(n), "zone": "Commander" if n == COMMANDER else "Main",
                "category": category(n, oracle[n])}
            for n in dict.fromkeys(names)}
    counts = {n: {m: [0, 0] for m in METRICS} for n in rows}
    outcomes, tutor_events = Counter(), Counter()
    for game in games:
        outcome = game["outcome"]
        outcomes[outcome] += 1
        if outcome not in {"win", "loss", "draw"}:
            continue
        seen = {m: set() for m in METRICS}
        seen["overall"].update(rows)
        for e in game["events"]:
            card, kind = e.get("card"), e.get("event")
            if card not in rows:
                continue
            if kind == "access" and e.get("source_kind") in {"natural", "fetch"} and card != COMMANDER:
                seen["drawn"].add(card)
                if e.get("own_turn", 999) <= 4:
                    seen["t4"].add(card)
            if kind in {"cast", "land", "tutor_board"}:
                seen["played"].add(card)
            if kind == "tutor_draw":
                seen["tutored"].add(card)
                tutor_events[card] += 1
        for metric, cards in seen.items():
            for card in cards:
                counts[card][metric][0] += 1
                counts[card][metric][1] += outcome == "win"
    for n, row in rows.items():
        for metric in METRICS:
            add_metric(row, metric, *counts[n][metric])
        row["tutor_draw_events"] = tutor_events[n]
    for metric in ("drawn", "played", "t4"):
        for row in rows.values():
            value = row[metric + "_wr"]
            row[metric + "_rank"] = (1 + sum(r[metric + "_n"] >= 20 and r[metric + "_wr"] > value
                    for r in rows.values())) if row[metric + "_n"] >= 20 else None
    for row in rows.values():
        ranks = [row[m + "_rank"] for m in ("drawn", "played", "t4")]
        row["rank_sum"] = sum(ranks) if all(ranks) else None
    return list(rows.values()), outcomes


def write(path, dest):
    with path.open() as f:
        rows, outcomes = aggregate(json.loads(line) for line in f if line.strip())
    dest.mkdir(parents=True, exist_ok=True)
    with (dest/"cards.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (dest/"summary.json").write_text(json.dumps(dict(outcomes), indent=2))
    def cell(row, metric):
        wr, n = row[metric+"_wr"], row[metric+"_n"]
        return "–" if wr is None else f"{wr:.1f}% ({n})"
    colors = {"Land": "#E5E7EB", "Mana/Ramp": "#D5EAD6", "Interaktion/Schutz": "#E7DDF3",
              "Kreaturen": "#FFF1D6", "Utility": "#DCE9F4", "Commander": "#FFE3AC"}
    body = "".join('<tr style="background:' + colors[r["category"]] + '"><td>' + escape(r["card"]) + "</td><td>" +
                   "</td><td>".join(cell(r, m) for m in ("drawn", "played", "t4", "tutored")) +
                   "</td><td>" + str(r["rank_sum"] or "–") + "</td></tr>" for r in rows)
    (dest/"report.html").write_text("""<!doctype html><meta charset="utf-8"><title>Sarkhan B3</title>
<style>body{font:15px system-ui;margin:2rem}table{border-collapse:collapse}th,td{padding:.5rem;border-bottom:1px solid #ccc;text-align:left}th{cursor:pointer}</style>
<h1>Sarkhan B3</h1><p>""" + escape(str(dict(outcomes))) + """</p>
<table><thead><tr><th>Karte</th><th>Drawn</th><th>Played</th><th>T4</th><th>Tutor Draw</th><th>Rangsumme</th></tr></thead><tbody>""" +
        body + """</tbody></table><script>document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{
let b=document.querySelector('tbody'),d=h.dataset.d==='1'?-1:1;h.dataset.d=d;
[...b.rows].sort((a,c)=>d*(i===0?a.cells[i].textContent.localeCompare(c.cells[i].textContent):
(parseFloat(a.cells[i].textContent)||0)-(parseFloat(c.cells[i].textContent)||0))).forEach(r=>b.appendChild(r))
})</script>""")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("games", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    write(args.games, args.destination)
