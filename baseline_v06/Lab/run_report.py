"""Per-run combined card report for Lab JSONL logs."""
import argparse
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path


def wilson(w, n):
    if not n:
        return None, None
    z = 1.96
    p = w / n
    d = 1 + z*z/n
    mid = (p + z*z/(2*n))/d
    radius = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return 100*(mid-radius), 100*(mid+radius)


def report(paths):
    cards = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    cohort = None
    seen = set()
    specs = {}
    outcomes = defaultdict(int)
    for path in paths:
        with path.open(encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                g = json.loads(line)
                outcomes[g.get("outcome", "missing")] += 1
                meta = g.get("swap_log")
                if not meta:
                    if g.get("outcome") in ("win", "loss", "draw"):
                        raise ValueError("Missing swap metadata")
                    continue
                if cohort is None:
                    cohort = meta["cohort"]
                if cohort != meta["cohort"]:
                    raise ValueError("Mixed cohorts")
                key = (tuple(sorted(meta["deck_slots"])), g["seed"])
                if key in seen:
                    raise ValueError("Duplicate game")
                seen.add(key)
                specs.update(meta["card_specs"])
                for name in meta["deck_slots"]:
                    cards[name]
                if g.get("outcome") not in ("win", "loss", "draw"):
                    continue
                win = int(g["outcome"] == "win")
                for name, rec in g["records"].items():
                    access = rec["access"]
                    natural = bool(access and (access[1] in ("opening", "turn")
                                              or str(access[1]).startswith("engine:")))
                    for metric, applies in (("overall", True), ("drawn", natural),
                                            ("played", rec["played"] is not None),
                                            ("t4", natural and access[0] <= 4)):
                        if applies:
                            cards[name][metric][0] += 1
                            cards[name][metric][1] += win
                for kind in ("land", "ramp", "unit"):
                    # Lab groups use mutually exclusive kinds; exclude commander.
                    n = sum(specs[k].get("is_" + kind, specs[k]["kind"] == kind)
                            for k in meta["deck_slots"][1:])
                    counts[kind][n][0] += 1
                    counts[kind][n][1] += win
    valid = sum(outcomes.get(k, 0) for k in ("win", "loss", "draw"))
    base_wr = 100 * outcomes.get("win", 0) / valid if valid else 0
    rows = []
    for name, metrics in sorted(cards.items()):
        row = dict(card=name, kind=specs[name]["kind"])
        if "origin" in specs[name]: row["origin"] = specs[name]["origin"]
        for metric in ("overall", "drawn", "played", "t4"):
            n, w = metrics.get(metric, [0, 0])
            row.update({metric+"_n": n, metric+"_wins": w,
                        metric+"_wr": 100*w/n if n else None})
            row[metric+"_ci_low"], row[metric+"_ci_high"] = wilson(w, n)
        row["coverage_target_met"] = row["drawn_n"] >= 100 and row["t4_n"] >= 40
        row["situationality_review"] = (
            "Review" if row["drawn_n"] >= 100 and
            (row["played_n"] / row["drawn_n"] < .35 or
             (row["played_n"] >= 20 and
              base_wr > 0 and abs(row["played_wr"] - row["drawn_wr"]) >= .25 * base_wr))
            else "Unassessed")
        rows.append(row)
    for metric in ("drawn", "played", "t4"):
        eligible = sorted((r for r in rows if r[metric+"_n"] >= 20),
                          key=lambda r: -r[metric+"_wr"])
        last, rank = None, None
        for i, row in enumerate(eligible, 1):
            if row[metric+"_wr"] != last:
                rank = i
                last = row[metric+"_wr"]
            row[metric+"_rank"] = rank
    for row in rows:
        ranks = [row.get(m+"_rank") for m in ("drawn", "played", "t4")]
        row["rank_sum"] = sum(ranks) if all(ranks) else None
    return dict(cohort=cohort, outcomes=dict(outcomes), base_wr=base_wr, cards=rows,
                composition={k: {n: dict(n=v[0], wins=v[1], wr=100*v[1]/v[0])
                                 for n,v in groups.items()} for k,groups in counts.items()})


def html_report(data):
    """Compact swap report. Every displayed numeric field has its own sort key."""
    esc = lambda v: html.escape(str(v), quote=True)
    colors = {"land":"#e5e7eb","ramp":"#d5ead6","unit":"#fff1d6",
              "counter":"#e7ddf3","remove":"#e7ddf3","protect":"#e7ddf3","wipe":"#e7ddf3"}
    new_colors = {"land":"#b8c0cc","ramp":"#93c59a","unit":"#e7c280",
                  "counter":"#ba9fd5","remove":"#ba9fd5","protect":"#ba9fd5","wipe":"#ba9fd5"}
    # key, label, type, optional
    columns = [("card","Karte","text",False), ("origin","Herkunft","text",False),
               ("drawn_wr","Drawn WR","percent",False), ("drawn_n","Drawn N","number",False),
               ("played_wr","Played WR","percent",False), ("played_n","Played N","number",False),
               ("t4_wr","T4 WR","percent",False), ("t4_n","T4 N","number",False),
               ("rank_sum","Rank Sum","number",False), ("tag","Tag","text",not any(r.get("tag") for r in data["cards"])),
               ("kind","Kategorie","text",True), ("overall_wr","In Deck WR","percent",True),
               ("overall_n","In Deck N","number",True), ("relative_effect","Relativer Effekt","number",True),
               ("coverage_target_met","N-Ziel erreicht","text",True)]
    for metric, label in (("drawn","Drawn"),("played","Played"),("t4","T4")):
        columns.extend([(metric+"_ci_low",label+" CI min","number",True),
                        (metric+"_ci_high",label+" CI max","number",True)])
    columns = [col for col in columns if col[0] != "relative_effect"
               or any(r.get("relative_effect") is not None for r in data["cards"])]
    def header(cols):
        return "".join("<th"+(" hidden data-extra" if extra else "")+
                       "><button type='button' data-type='"+typ+"'>"+esc(label)+
                       " <span aria-hidden='true'>↕</span></button></th>"
                       for _,label,typ,extra in cols)
    def cell(value, typ, extra=False):
        attrs = " hidden data-extra" if extra else ""
        if value is None: return "<td"+attrs+" data-missing='1'></td>"
        raw = str(value)
        if typ == "percent": label = f"{value:.1f} %"
        elif isinstance(value,float): label = f"{value:.2f}"
        else: label = raw
        return "<td"+attrs+" data-sort='"+esc(raw)+"'>"+esc(label)+"</td>"
    body = []
    for row in data["cards"]:
        color = (new_colors if row.get("origin") == "new" else colors).get(row["kind"], "#dce9f4")
        if row["card"] == "Aragorn, the Uniter": color = "#ffe3ac"
        if row.get("tag") == "OUT": color = "#eeeeee"
        values = dict(row)
        values["origin"] = {"existing":"Main","new":"Sideboard"}.get(row.get("origin"), "Unbekannt")
        body.append("<tr style='background:"+color+"'>"+
                    "".join(cell(values.get(k),typ,extra) for k,_,typ,extra in columns)+"</tr>")
    composition = []
    for kind, groups in data["composition"].items():
        for n, v in sorted(groups.items(), key=lambda x:int(x[0])):
            composition.append("<tr>" + cell(kind,"text") + cell(int(n),"number") +
                               cell(v["n"],"number") + cell(v["wr"],"percent") + "</tr>")
    outcomes = data["outcomes"]
    valid = sum(outcomes.get(k,0) for k in ("win","loss","draw"))
    summary = (f"Deck-WR <strong>{data['base_wr']:.1f} %</strong> · Gültig {valid} · "
               f"Siege {outcomes.get('win',0)} · Niederlagen {outcomes.get('loss',0)} · "
               f"Remis {outcomes.get('draw',0)} · Unvollständig {outcomes.get('limit',0)} · "
               f"Fehler {outcomes.get('error',0)}")
    composition_html = ""
    if any(len(groups)>1 for groups in data["composition"].values()):
        composition_html = ("<details><summary>Deckzusammensetzung</summary><table class='sortable'>"
            "<thead><tr>"+header([(k,l,t,False) for k,l,t in
            [("kind","Typ","text"),("n","Anzahl","number"),("games","Partien","number"),("wr","WR","percent")]])+
            "</tr></thead><tbody>"+"".join(composition)+"</tbody></table></details>")
    return """<!doctype html><html lang="de"><meta charset="utf-8">
<title>MTG Swap Report</title><style>html{-webkit-text-size-adjust:none;text-size-adjust:none}
body{width:max-content;min-width:calc(100% - 48px);margin:24px}
table{min-width:100%}

body{font:15px system-ui,sans-serif;margin:24px;color:#202124}
table{border-collapse:collapse;margin:12px 0;font-variant-numeric:tabular-nums}
td,th{padding:6px 9px;border:1px solid #ccd0d5;text-align:left;white-space:nowrap}
th{background:#eee;position:sticky;top:0}button{cursor:pointer;border:0;background:transparent;font:inherit;font-weight:600}
[hidden]{display:none!important}.scroll{overflow:visible;max-height:none;width:max-content;min-width:100%}
input{font:inherit}summary{cursor:pointer}small{color:#454950}
</style><h1>MTG Swap Report</h1>""" + (
        "<p>"+summary+"</p><p><small>Herkunft bezieht sich auf die Referenzliste. "
        "N bezeichnet Partien je Bedingung. Klick auf eine Spalte sortiert sie.</small></p>"
        "<p><label>Suche <input id='search' type='search' placeholder='Karte suchen'></label> · "
        "<label><input id='extra' type='checkbox'> Details anzeigen</label></p>"
        "<div class='scroll'><table id='cards' class='sortable'><thead><tr>"+header(columns)+
        "</tr></thead><tbody>"+"".join(body)+"</tbody></table></div>"+composition_html+
        "<details><summary>Testkohorte</summary><p>"+esc(data["cohort"])+"</p></details>"+
        """<script>
document.querySelectorAll('table.sortable').forEach(table=>{
 let current=-1, asc=true;
 table.querySelectorAll('thead th button').forEach((button,i)=>{
  button.addEventListener('click',()=>{
   asc=current===i?!asc:true;current=i;
   const body=table.tBodies[0], numeric=button.dataset.type!=='text';
   const rows=Array.from(body.rows);
   rows.sort((a,b)=>{
    const x=a.cells[i],y=b.cells[i];
    if(x.dataset.missing||y.dataset.missing)return x.dataset.missing===y.dataset.missing?0:x.dataset.missing?1:-1;
    const u=x.dataset.sort||'',v=y.dataset.sort||'';
    const d=numeric?Number(u)-Number(v):u.localeCompare(v,'de',{numeric:true});
    return asc?d:-d;
   });
   rows.forEach(row=>body.appendChild(row));
   table.querySelectorAll('thead th').forEach((th,j)=>{
    th.removeAttribute('aria-sort');
    th.querySelector('span').textContent=j===i?(asc?'↑':'↓'):'↕';
   });
   button.parentElement.setAttribute('aria-sort',asc?'ascending':'descending');
  });
 });
});
document.getElementById('extra').addEventListener('change',e=>{
 document.querySelectorAll('[data-extra]').forEach(el=>el.hidden=!e.target.checked);
});
document.getElementById('search').addEventListener('input',e=>{
 const q=e.target.value.toLocaleLowerCase('de');
 Array.from(document.querySelector('#cards tbody').rows).forEach(r=>{
  r.hidden=!r.cells[0].textContent.toLocaleLowerCase('de').includes(q);
 });
});
</script></html>""")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("logs", nargs="+", type=Path)
    p.add_argument("--out", required=True, type=Path, help="New output directory")
    p.add_argument("--baseline", type=Path, help="Reference Lab deck for origin colours")
    p.add_argument("--regression", type=Path, help="Regression JSON for the same cohort")
    a = p.parse_args()
    data = report(a.logs)
    if a.baseline:
        if a.baseline.suffix.lower() == ".txt":
            zone = None
            base = set()
            for line in a.baseline.read_text(encoding="utf8").splitlines():
                if line.startswith("[") and line.endswith("]"):
                    zone = line[1:-1]
                elif zone in ("Maindeck", "Commander") and line.startswith("1 "):
                    base.add(line[2:] + "#1")
            if not base: raise ValueError("Keine Referenzkarten gefunden")
        else:
            from pilot import load
            base = set(load(a.baseline))
        present = {row["card"] for row in data["cards"]}
        for name in sorted(base - present):
            row = dict(card=name, kind="unknown", origin="existing")
            for metric in ("overall", "drawn", "played", "t4"):
                row.update({metric+"_n": 0, metric+"_wins": 0, metric+"_wr": None,
                            metric+"_ci_low": None, metric+"_ci_high": None})
            row.update(drawn_rank=None, played_rank=None, t4_rank=None, rank_sum=None)
            data["cards"].append(row)
        for row in data["cards"]:
            row["origin"] = "existing" if row["card"] in base else "new"
    if a.regression:
        reg = json.loads(a.regression.read_text(encoding="utf8"))
        if reg["cohort"] != data["cohort"]:
            raise ValueError("Regression cohort mismatch")
        lookup = {c["card"]: c for c in reg["cards"]}
        for row in data["cards"]:
            c = lookup.get(row["card"], {})
            row["tag"] = c.get("tag")
            row["relative_effect"] = c.get("relative_effect")
    a.out.mkdir(exist_ok=False, parents=True)
    (a.out/"report.html").write_text(html_report(data), encoding="utf8")
    (a.out/"summary.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    fields = ["card", "kind"] + [m+"_"+v for m in ("overall","drawn","played","t4")
                                for v in ("n","wins","wr")] + ["drawn_rank","played_rank","t4_rank","rank_sum","coverage_target_met","situationality_review","origin","tag","relative_effect"] + [m+"_ci_"+v for m in ("overall","drawn","played","t4") for v in ("low","high")]
    with (a.out/"cards.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(data["cards"])


if __name__ == "__main__":
    main()
