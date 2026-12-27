"""Render the reviewed full B4 pool; keep restricted observations separate."""
import argparse
import csv
import html
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "projects/aragorn"
FULL = PROJECT / "results/2026-12-27-b4-integrated"
RESTRICTED = PROJECT / "results/2026-12-27-b4-constrained4"
TAGS = {"S": "Strong", "U": "Uncertain", "W": "Weak"}


def read_notes(path):
    result = {}
    for line in path.read_text(encoding="utf8").splitlines():
        if not line.strip():
            continue
        number, tag, reason = line.split(" ", 2)
        if int(number) in result or tag not in TAGS or not reason.strip():
            raise ValueError(f"Invalid review line: {line}")
        result[int(number)] = (TAGS[tag], reason)
    return result


def read_rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    full = [r for r in read_rows(FULL / "cards.csv") if r["origin"] != "Commander"]
    names_hash = hashlib.sha256(json.dumps([r["card"] for r in full], ensure_ascii=False).encode()).hexdigest()
    if names_hash != "bf406979da4da731e96fb0b469d9c7287b786e188c344966650ebc4bb0a78f12":
        raise ValueError("Full-pool order changed; review notes require remapping")
    prior_flags = {r["card"]: r.get("high_situationality", False)
                   for r in json.loads((PROJECT / "qualitative_review_b4.json").read_text())}
    restricted = {r["card"]: r for r in read_rows(RESTRICTED / "cards.csv")}
    reviewed = json.loads((PROJECT / "constrained_judgments_b4.json").read_text())
    first = read_notes(PROJECT / "reviews/b4_full_review_notes.txt")
    second = read_notes(PROJECT / "reviews/b4_restricted_review_notes.txt")
    if set(first) != set(range(1, len(full) + 1)):
        raise ValueError("Full review does not cover every card exactly once")
    if set(reviewed) - {full[i-1]["card"] for i in second}:
        raise ValueError("Previously reviewed restricted cards are missing notes")
    if set(reviewed) - {r["card"] for r in full}:
        raise ValueError("Restricted review contains unknown cards")
    rows = []
    for i, source in enumerate(full, 1):
        name = source["card"]
        tag, reason = first[i]
        row = {"card": name, "origin": source["origin"], "category": source["category"],
               "full_tag": tag, "full_reason": reason}
        row["high_situationality"] = "Yes" if prior_flags.get(name) else ""
        for key in ("drawn", "played", "t4"):
            for suffix in ("wr", "n"):
                row[f"full_{key}_{suffix}"] = source.get(f"{key}_{suffix}", "")
        row["full_rank_sum"] = source.get("rank_sum", "")
        used_restricted = i in second
        row["restricted_reviewed"] = "Yes" if used_restricted else "No"
        for key in ("drawn", "played", "t4"):
            for suffix in ("wr", "n"):
                row[f"restricted_{key}_{suffix}"] = (
                    restricted[name].get(f"{key}_{suffix}", "") if used_restricted else "")
        row["restricted_rank_sum"] = restricted[name].get("rank_sum", "") if used_restricted else ""
        if i in second:
            tag, reason = second[i]
            row["decision_reason"] = reason
        else:
            row["decision_reason"] = reason
        row["tag"] = tag
        rows.append(row)
    args.out.mkdir(parents=True, exist_ok=False)
    with (args.out / "cards.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "review.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")
    counts = Counter((r["origin"], r["tag"]) for r in rows)
    esc = html.escape

    def metric(row, cohort, key):
        n = row.get(f"{cohort}_{key}_n", "")
        wr = row.get(f"{cohort}_{key}_wr", "")
        return f"{float(wr):.1f}% ({n})" if wr and n else "—"

    def cell(value):
        return "<td>" + esc(str(value)) + "</td>"

    body = []
    for i, row in enumerate(rows):
        values = [row["card"], row["origin"], row["tag"],
                  *[metric(row, "full", k) for k in ("drawn", "played", "t4")],
                  row["full_rank_sum"] or "—",
                  *[metric(row, "restricted", k) for k in ("drawn", "played", "t4")],
                  row["restricted_rank_sum"] or "—", row["high_situationality"] or "—", row["decision_reason"]]
        cells = "".join(cell(v) for v in values)
        cells = cells.replace("<td>", f'<td><button class="inspect" data-i="{i}">Inspect</button> ', 1)
        palette = {"Land": ("#E5E7EB", "#B8C0CC"), "Mana/Ramp": ("#D5EAD6", "#93C59A"),
                   "Interaction/Protection": ("#E7DDF3", "#BA9FD5"),
                   "Creature": ("#FFF1D6", "#E7C280"), "Utility": ("#DCE9F4", "#9BBFDF")}
        colour = "#EEEEEE" if row["tag"] == "Weak" else palette.get(
            row["category"], ("#ffffff", "#ffffff"))[row["origin"] == "Testboard"]
        body.append(f'<tr class="{row["tag"]}" style="background:{colour}">{cells}</tr>')
    headers = ["Card", "Origin", "Tag", "Full D", "Full P", "Full T4", "Full rank",
               "Restricted D", "Restricted P", "Restricted T4", "Restricted rank", "High situationality", "Reason"]
    summary = " · ".join(f"{origin} {tag}: {counts[origin,tag]}" for origin in ("Main", "Testboard")
                         for tag in ("Strong", "Uncertain", "Weak"))
    payload = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Aragorn B4 pool requalification</title>
<style>
*{box-sizing:border-box}html{-webkit-text-size-adjust:none;text-size-adjust:none}
body{font:15px system-ui,sans-serif;color:#17212b;background:#fff;margin:24px;width:max-content;min-width:0}
table{border-collapse:collapse}th,td{padding:8px 10px;border:1px solid #cbd5df;text-align:left;vertical-align:top}
th{background:#e5e7eb;cursor:pointer;white-space:nowrap}td:nth-child(-n+11){white-space:nowrap}
td:last-child{min-width:480px;max-width:680px}tr.Strong{background:#e4f2e5}
tr.Uncertain{background:#fff4d8}tr.Weak{background:#eee;color:#555}
button,input{font:inherit}button{cursor:pointer}dialog{max-width:850px;border:1px solid #999;border-radius:8px}
dialog img{width:240px;float:right;margin:12px}pre{white-space:pre-wrap;max-width:510px}
</style><h1>Aragorn · B4 pool requalification</h1>
<p>Full-pool review first. Restricted results are shown separately for cards examined in the second pass. No samples are pooled.
Tags are qualitative decisions for this deck, not causal card effects. No deck changes are approved. The commander is assessed separately and is not tagged.</p>
<p>SUMMARY</p><p>Drawn / Played / T4 are conditional win rates with N. Rank sums only compare within a cohort.
Weak means low priority for this pool. High situationality and user overrides remain separate from these tags.</p>
<p><a href="cards.csv">CSV</a> · <a href="review.json">Review data</a> ·
<a href="../2026-12-27-b4-integrated/report.html">Full source</a> ·
<a href="../2026-12-27-b4-constrained4/report.html">Restricted source</a></p>
<p><input id="search" placeholder="Filter cards or reasons"></p>
<table id="cards"><thead><tr>HEADERS</tr></thead><tbody>ROWS</tbody></table>
<dialog id="details"><button id="close">Close</button><h2 id="title"></h2><img id="art" alt="Card image"><pre id="info"></pre></dialog>
<script>
const data=PAYLOAD, table=document.querySelector('#cards');
document.querySelectorAll('th').forEach((h,i)=>{let asc=true;h.tabIndex=0;function sort(){
let rows=[...table.tBodies[0].rows];rows.sort((a,b)=>{let x=a.cells[i].innerText,y=b.cells[i].innerText;
if(x==='—')return y==='—'?0:1;if(y==='—')return -1;
let nx=parseFloat(x),ny=parseFloat(y);return (Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))*(asc?1:-1)});
rows.forEach(r=>table.tBodies[0].append(r));asc=!asc}h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}});
document.querySelector('#search').oninput=e=>{let q=e.target.value.toLowerCase();[...table.tBodies[0].rows].forEach(r=>r.hidden=!r.innerText.toLowerCase().includes(q))};
const dialog=document.querySelector('#details');document.querySelector('#close').onclick=()=>dialog.close();
document.querySelectorAll('.inspect').forEach(b=>b.onclick=()=>{let d=data[+b.dataset.i];
document.querySelector('#title').textContent=d.card;document.querySelector('#info').textContent=JSON.stringify(d,null,2);
document.querySelector('#art').src='https://api.scryfall.com/cards/named?format=image&exact='+encodeURIComponent(d.card);dialog.showModal()});
</script></html>"""
    page = (page.replace("SUMMARY", esc(summary))
            .replace("HEADERS", "".join(f"<th>{esc(h)}</th>" for h in headers))
            .replace("ROWS", "".join(body)).replace("PAYLOAD", payload))
    (args.out / "report.html").write_text(page, encoding="utf8")
    print(dict(counts))


if __name__ == "__main__":
    main()
