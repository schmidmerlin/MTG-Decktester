"""Render the full combined exploration table from saved observations."""
import argparse
import csv
import json
import math
from html import escape
from pathlib import Path


def render(path):
    path = Path(path)
    with (path / "cards.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = list(reader.fieldnames), list(reader)
    from .pool_review import data
    cards = data()
    for field in ("bracket", "category", "tutored_n", "tutored_wins", "tutored_wr",
                  "tutored_lo", "tutored_hi", "overall_lo", "overall_hi"):
        if field not in fields:
            fields.append(field)
    for r in rows:
        r.update(bracket="B3", category=cards[r["card"]]["type_line"],
                 tutored_n=0, tutored_wins=0, tutored_wr="", tutored_lo="", tutored_hi="")
        n, w = int(r["overall_n"]), int(r["overall_wins"])
        if n:
            p, z = w/n, 1.959963984540054
            c = (p+z*z/(2*n))/(1+z*z/n)
            d = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
            r["overall_lo"], r["overall_hi"] = max(0,100*(c-d)), min(100,100*(c+d))
        else:
            r["overall_lo"] = r["overall_hi"] = ""
    for key in ("drawn", "played", "t4"):
        values = sorted((float(r[key+"_wr"]) for r in rows if int(r[key+"_n"]) >= 20), reverse=True)
        ranks = {}
        for i, v in enumerate(values, 1):
            ranks.setdefault(v, i)
        for r in rows:
            r[key+"_rank"] = ranks.get(float(r[key+"_wr"]), "") if int(r[key+"_n"]) >= 20 else ""
    for r in rows:
        ranks = [r[k+"_rank"] for k in ("drawn", "played", "t4")]
        r["rank_sum"] = sum(ranks) if all(ranks) else ""
        for k in ("drawn", "played", "t4"):
            n, w = int(r[k+"_n"]), int(r[k+"_wins"])
            for suffix in ("lo", "hi"):
                if k+"_"+suffix not in fields:
                    fields.append(k+"_"+suffix)
            if n:
                p, z = w/n, 1.959963984540054
                center = (p+z*z/(2*n))/(1+z*z/n)
                margin = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
                r[k+"_lo"], r[k+"_hi"] = max(0,100*(center-margin)), min(100,100*(center+margin))
            else:
                r[k+"_lo"] = r[k+"_hi"] = ""
    with (path / "cards.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    m = json.loads((path / "manifest.json").read_text())
    (path / "summary.json").write_text(json.dumps(dict(outcomes=m["outcomes"],
        technical_limits=m["outcomes"].get("limit", 0), games=m["games"],
        wr=100*m["outcomes"].get("win",0)/sum(m["outcomes"].get(k,0) for k in ("win","loss","draw"))),
        indent=2)+"\n")
    (path / "selection.json").write_text(json.dumps(dict(bracket="B3",
        blocks=m["blocks"], note="Full block selections in manifest.json"), indent=2)+"\n")
    (path / "sources.csv").write_text("source,access_events\n")
    (path / "composition.csv").write_text("zone,role,count\n" + "\n".join(
        f"{zone},cards,{sum(r['origin']==zone for r in rows)}" for zone in ("commander","main","candidate"))+"\n")
    def cell(r, k):
        v = r[k+"_wr"]
        if v == "":
            return '<td data-v="">–</td>'
        return (f'<td data-v="{v}" title="{r[k+"_wins"]} Siege · 95% Wilson {float(r[k+"_lo"]):.1f}–{float(r[k+"_hi"]):.1f}%">'
                f'{float(v):.1f}% ({r[k+"_n"]})</td>')
    colors = {"main": "#e6def5", "candidate": "#e0ecf6", "commander": "#d4c7eb"}
    body = []
    for r in sorted(rows, key=lambda r: (int(r["rank_sum"]) if r["rank_sum"] else 9999, r["card"])):
        body.append(f'<tr style="background:{colors[r["origin"]]}"><td>{escape(r["card"])}</td>'
                    f'<td>{escape(r["origin"])}</td>'+''.join(cell(r,k) for k in ("drawn","played","t4","overall"))+
                    ''.join(f'<td data-v="{r[k+"_rank"]}">{r[k+"_rank"] or "–"}</td>' for k in ("drawn","played","t4"))+
                    f'<td data-v="{r["rank_sum"]}">{r["rank_sum"] or "–"}</td></tr>')
    html = '''<!doctype html><html lang="de"><meta charset="utf-8"><title>Gandalf B3 Exploration</title>
<style>body{font:15px system-ui;margin:2rem}td,th{padding:.45rem;border-bottom:1px solid #aaa;text-align:left}th{cursor:pointer;position:sticky;top:0;background:white}table{border-collapse:collapse}</style>
<h1>Gandalf B3 – Exploration</h1><p>GAMES</p>
<p>Drawn N · Played N · T4 N · Rank sum. Tutorzugriffe wurden in diesem Lauf nicht separat erfasst.</p>
<p>Alle Karten aus allen passenden Partien. Drawn und T4 enthalten Fetch-Zugriffe. Played umfasst auch gefetchte Länder. Zahlen in Klammern zeigen N. Über den Spalten lässt sich sortieren. Violett markiert das Originaldeck, Blau den Kandidatenpool.</p>
<p>Die bedingten WR sind keine kausalen Karteneffekte. Kleine Stichproben, Spielzeit und unterschiedliche Mitkarten beeinflussen die Werte. Intervalle stehen im Tooltip. Limits sind ausgeschlossen.</p>
<table><thead><tr><th>Karte</th><th>Zone</th><th>WR Drawn</th><th>WR Played</th><th>WR Drawn bis T4</th><th>WR Overall</th><th>Rank Drawn</th><th>Rank Played</th><th>Rank T4</th><th>Rank sum</th></tr></thead><tbody>BODY</tbody></table>
<script>document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let b=document.querySelector('tbody'),d=h.dataset.dir==='1'?-1:1;h.dataset.dir=d;let v=r=>r.cells[i].dataset.v??r.cells[i].textContent;[...b.rows].sort((a,c)=>d*(i<2?v(a).localeCompare(v(c)):(Number(v(a)||-1)-Number(v(c)||-1)))).forEach(r=>b.appendChild(r))})</script></html>'''
    (path / "report.html").write_text(html.replace("GAMES", escape(
        f'{m["games"]} Partien, {m["outcomes"].get("win",0)} Siege, {m["outcomes"].get("loss",0)} Niederlagen, '
        f'{m["outcomes"].get("limit",0)} Limits, {len(m["blocks"])} Varianten')).replace("BODY","".join(body)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    render(p.parse_args().path)
