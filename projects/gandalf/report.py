"""Card-level conditional win rates from completed B3 games."""
import argparse
import csv
import json
import math
from collections import Counter
from html import escape
from pathlib import Path
from .audit import HERE
from .run_b3 import deck


def aggregate(path):
    zones = deck()
    names = zones["Commander"] + zones["Maindeck"] + zones["Testboard"]
    stats = {n: {k: [0, 0] for k in ("drawn", "played", "t4")} for n in names}
    outcomes = Counter()
    with path.open() as f:
        for line in f:
            game = json.loads(line)
            outcome = game["outcome"]
            outcomes[outcome] += 1
            if outcome not in ("win", "loss", "draw"):
                continue
            seen = {k: set() for k in ("drawn", "played", "t4")}
            for event in game["events"]:
                card = event.get("card")
                if card not in stats:
                    continue
                kind = event["event"]
                if kind == "access" and event.get("source_kind", "natural" if event.get("source") == "opening" else "") in ("natural", "fetch"):
                    seen["drawn"].add(card)
                    if event.get("own_turn", 999) <= 4:
                        seen["t4"].add(card)
                if kind in ("cast", "land"):
                    seen["played"].add(card)
            for metric, cards in seen.items():
                for card in cards:
                    stats[card][metric][0] += 1
                    stats[card][metric][1] += outcome == "win"
    return zones, stats, outcomes


def write(path, dest, label="Gandalf B3"):
    zones, stats, outcomes = aggregate(path)
    dest.mkdir(parents=True, exist_ok=True)
    with (HERE / "roles.csv").open(newline="") as f:
        roles = {r["card"]: r["primary_role"] for r in csv.DictReader(f)}
    rows = []
    valid = sum(outcomes[k] for k in ("win", "loss", "draw"))
    tutors = {n: [0, 0] for n in stats}
    sources = Counter()
    with path.open() as f:
        for line in f:
            game = json.loads(line)
            if game["outcome"] not in ("win", "loss", "draw"):
                continue
            seen = set()
            for e in game["events"]:
                if e["event"] == "access":
                    sources[e.get("source", "unknown")] += 1
                    if e.get("source_kind") == "tutor" and e.get("card") in tutors:
                        seen.add(e["card"])
            for n in seen:
                tutors[n][0] += 1
                tutors[n][1] += game["outcome"] == "win"

    def metric(row, key, n, wins):
        row[key+"_n"], row[key+"_wins"] = n, wins
        if not n:
            for k in ("wr", "lo", "hi"):
                row[key+"_"+k] = ""
            return
        p, z = wins/n, 1.959963984540054
        center = (p + z*z/(2*n))/(1+z*z/n)
        margin = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        row.update({key+"_wr": 100*p, key+"_lo": max(0, 100*(center-margin)),
                    key+"_hi": min(100, 100*(center+margin))})

    for zone in ("Commander", "Maindeck", "Testboard"):
        for n in dict.fromkeys(zones[zone]):
            row = dict(card=n, copies=zones[zone].count(n), zone=zone, origin=zone, role=roles.get(n, ""),
                       category=roles.get(n, ""), bracket="B3")
            metric(row, "overall", valid, outcomes["win"])
            metric(row, "tutored", *tutors[n])
            for key in ("drawn", "played", "t4"):
                metric(row, key, *stats[n][key])
            rows.append(row)
    for key in ("drawn", "played", "t4"):
        ordered = sorted({r[key+"_wr"] for r in rows if r[key+"_n"]}, reverse=True)
        ranks = {v: i+1 for i, v in enumerate(ordered)}
        for r in rows:
            r[key+"_rank"] = ranks.get(r[key+"_wr"], "")
    for r in rows:
        ranks = [r[k+"_rank"] for k in ("drawn", "played", "t4")]
        r["rank_sum"] = sum(ranks) if all(ranks) else ""
    with (dest / "cards.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (dest / "summary.json").write_text(json.dumps(
        dict(outcomes=dict(outcomes), technical_limits=outcomes["limit"],
             decided=valid, wins=outcomes["win"], wr=100*outcomes["win"]/valid if valid else None),
        indent=2) + "\n")
    with (dest / "sources.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "access_events"])
        w.writerows(sorted(sources.items()))
    with (dest / "composition.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["zone", "role", "count"])
        w.writerows((z, r, count) for (z, r), count in sorted(Counter(
            (row["zone"], row["role"]) for row in rows).items()))
    (dest / "selection.json").write_text(json.dumps(zones, indent=2, ensure_ascii=False)+"\n")
    def cell(r, key):
        v = r[key + "_wr"]
        return "–" if v == "" else f'{v:.1f}% ({r[key + "_n"]})'
    colors = {"Land": "#d7e5d5", "Mana/Ramp": "#e3d6bc", "Karten/Selektion": "#d5e4f5",
              "Interaktion": "#f5d7d7", "Synergie/Angriff": "#e7dcf4", "Commander": "#d6c6eb"}
    body = "".join('<tr style="background:' + colors.get(r["role"], "#f3f5f7") + '"><td>' + escape(r["card"]) + "</td><td>" + escape(r["zone"]) + "</td><td>" + escape(r["role"]) +
                   "</td>" + "".join("<td>" + cell(r, k) + "</td>" for k in ("drawn", "played", "t4")) +
                   "</tr>" for r in rows)
    html = """<!doctype html><meta charset="utf-8"><title>Gandalf B3</title>
<style>body{font:15px system-ui;margin:2rem}table{border-collapse:collapse}td,th{padding:.45rem;border-bottom:1px solid #ccc;text-align:left}th{cursor:pointer}tr:nth-child(even){background:#f3f5f7}</style>
<h1>Gandalf B3</h1><p>Ergebnisse: """ + escape(str(dict(outcomes))) + """</p>
<p>Drawn N · Played N · T4 N · Rank sum. Die CSV enthält zusätzlich Konfidenzintervalle und Ränge.</p>
<p>WR je Partie, in der die Karte mindestens einmal gezogen, gespielt oder bis Ende des vierten eigenen Zuges gezogen wurde. Auswahl und Tutoren zählen nicht als Ziehen. Testboard und Commander bleiben ohne Ereignisse leer. Bedingte WR sind keine kausalen Effekte. Spaltenüberschriften sortieren.</p>
<table><thead><tr><th>Karte</th><th>Zone</th><th>Rolle</th><th>WR Drawn</th><th>WR Played</th><th>WR Drawn until end of T4</th></tr></thead><tbody>""" + body + """</tbody></table>
<script>document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let b=document.querySelector('tbody'),d=h.dataset.dir==='1'?-1:1;h.dataset.dir=d;let val=r=>r.cells[i].textContent;[...b.rows].sort((a,c)=>d*(i<3?val(a).localeCompare(val(c)):((parseFloat(val(a))||0)-(parseFloat(val(c))||0)))).forEach(r=>b.appendChild(r))})</script>"""
    (dest / "report.html").write_text(html.replace("Gandalf B3", escape(label)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("games", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--label", default="Gandalf B3")
    a = p.parse_args()
    write(a.games, a.destination, a.label)
