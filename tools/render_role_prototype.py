"""Render the role prototype's reproducible HTML report from its output files."""
import argparse
import csv
import html
import json
from pathlib import Path

def esc(x):
    return html.escape(str(x))

def table(headers, rows, ident):
    head = "".join("<th tabindex='0'>" + esc(h) + "</th>" for h in headers)
    body = "".join("<tr>" + "".join("<td>" + esc(c) + "</td>" for c in row) + "</tr>" for row in rows)
    return f"<p><input aria-label='Filter {ident}' placeholder='Filter table' oninput=\"filterTable('{ident}',this.value)\"></p><table id='{ident}'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    a = p.parse_args()
    d = a.directory
    load = lambda name: list(csv.DictReader((d/name).open(encoding="utf8")))
    registry = json.loads((d/"registry.json").read_text())
    contexts = load("role_contexts.csv")
    residuals = load("heldout_residuals.csv")
    joints = load("heldout_joint_roles.csv")
    metrics = json.loads((d/"metrics.json").read_text())
    pct = lambda x: f"{float(x)*100:.1f}%"
    pp = lambda x: f"{float(x)*100:+.1f}"
    cards = [(n, v["mana_value"], ", ".join(v["types"]), v["curve"], "".join(v.get("colors", [])) or "C",
              ", ".join(v["tags"]), str(v["mana_output"] or ""), "Yes" if v["key"] else "")
             for n,v in sorted(registry.items())]
    sample = [r for r in residuals if (r["focal"],r["board"]) in {
        ("finisher","combat"),("finisher","tokens"),("finisher","mana_creature"),
        ("intruder","mana_creature"),("intruder","variable_mana_creature"),
        ("commander","mana_creature"),("draw","mana_creature")}]
    sample.sort(key=lambda r:(r["focal"],r["board"]))
    examples = [(r["focal"],r["board"],r["present_casts"],r["absent_casts"],
                 pct(r["present_wr"]),pct(r["absent_wr"]),pp(r["residual_difference"]),
                 pp(r["lower_95"])+" to "+pp(r["upper_95"])) for r in sample]
    all_contexts = [(r["focal"],r["board"],r["count"],r["casts"],r["games"],
                     pct(r["win_rate"]),r["mean_turn"]) for r in contexts]
    joint_rows = [(r["focal"],r["board_a"],r["board_b"],
                   "/".join(r["games_"+i] for i in ("00","01","10","11")),
                   pp(r["residual_interaction"]),pp(r["lower_95"])+" to "+pp(r["upper_95"])) for r in joints]
    m = metrics["model"]
    doc = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 role prototype</title>
<style>html{-webkit-text-size-adjust:100%}body{font:16px/1.5 system-ui,sans-serif;color:#202936;margin:32px;background:#fafbfc}h1,h2{color:#17365a}table{border-collapse:collapse;background:white;font-size:14px}th,td{border:1px solid #cbd5e1;padding:6px 10px;text-align:left}th{background:#dce9f4;cursor:pointer}tr:nth-child(even){background:#f1f5f9}input{padding:7px;width:260px}a{color:#17578e}code{background:#e5e7eb;padding:2px 4px}</style>
<h1>Aragorn B4 · functional role prototype</h1>
<p>Existing 5,000-game sample. No new games. The full sample supplies descriptive counts. The first 2,000 games train the baseline and the remaining 3,000 provide a diagnostic comparison.</p>
<h2>What the test supports</h2>
<p>Roles make broad patterns visible. The expanded role model showed little predictive improvement on the later games. These observations do not establish that a card or package causes wins.</p>
"""
    doc += f"<p>Log loss {m['baseline']['log_loss']:.4f} baseline vs {m['roles']['log_loss']:.4f} with roles. Brier {m['baseline']['brier']:.4f} vs {m['roles']['brier']:.4f}. Improvement {m['improvement_baseline_minus_roles']['log_loss']:.4f}, game-bootstrap 95% interval {m['improvement_baseline_minus_roles']['cluster_bootstrap_95'][0]:.4f} to {m['improvement_baseline_minus_roles']['cluster_bootstrap_95'][1]:.4f}. Lower is better.</p>"
    doc += """<h2>Selected contexts</h2><p>First casts in the later 3,000 games. Present and absent refer to the board role before the cast. The adjusted difference compares mean observed-minus-predicted wins between the two groups, in percentage points. The baseline uses card identity, turn, spell number, creatures, power and lands. Intervals cluster by game and are uncorrected for multiple comparisons.</p>"""
    doc += table(["Focal","Board role","Present casts","Absent casts","Present WR","Absent WR","Residual difference (pp)","95% interval (pp)"],examples,"examples")
    doc += """<h2>Joint roles</h2><p>Exploratory four-cell contrasts from the later games. The interaction is the residual difference for both roles minus the two single-role differences. Every cell requires at least 50 distinct games. The four game counts appear in 00/01/10/11 order. Roles overlap, so some combinations are impossible. Intervals are uncorrected for multiple comparisons.</p>"""
    doc += table(["Focal","Board A","Board B","Games 00/01/10/11","Interaction (pp)","95% interval (pp)"],joint_rows,"joint")
    doc += """<h2>All descriptive contexts</h2><p>All valid games, first cast per card per game. Counts refer to casts and distinct games. A game may contribute several different cards. Tokens are not recorded as permanents. Token-producing cards are tagged as such.</p>"""
    doc += table(["Focal","Board role","Count","Casts","Games","WR","Mean turn"],all_contexts,"contexts")
    doc += """<h2>Card tags</h2><p>Multiple roles are allowed. Mana output describes potential production, with restrictions noted. Curve bands are early 0–2, mid 3–4 and late 5+. Commander and Intruder Alarm retain individual identifiers.</p>"""
    doc += table(["Card","MV","Type","Curve","Colour","Tags","Mana output","Key"],cards,"cards")
    doc += """<h2>Limitations and next steps</h2><p>Board roles describe potential functions, not available or activated abilities. The source logs omit token identities and opponents’ permanents. Entries and exits are reconciled at cast boundaries. A card must be cast to enter this analysis. Board development, survival and sequencing can explain associations. The same game can appear in several rows. The held-out portion was previously examined in the package study and is not a fresh external validation sample.</p>
<p>Use the role tables to generate hypotheses for review. Do not infer swap gains from these rates. For a later swap test, compare the actual deck variants on paired seeds and track playability, timing and outcomes.</p>
<h2>Data</h2><p><a href="registry.json">Card registry</a> · <a href="role_contexts.csv">All contexts</a> · <a href="heldout_residuals.csv">Residual contrasts</a> · <a href="heldout_joint_roles.csv">Joint roles</a> · <a href="key_cards.csv">Key cards</a> · <a href="metrics.json">Metrics</a></p>
<script>
function filterTable(id, q){for(const r of document.querySelectorAll('#'+id+' tbody tr'))r.style.display=r.textContent.toLowerCase().includes(q.toLowerCase())?'':'none'}
for(const t of document.querySelectorAll('table'))for(const [i,h] of [...t.tHead.rows[0].cells].entries()){
let dir=1;function sort(){let rows=[...t.tBodies[0].rows];rows.sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return dir*(x.trim()&&y.trim()&&Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))});rows.forEach(r=>t.tBodies[0].appendChild(r));dir*=-1}h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}}
</script></html>"""
    (d/"report.html").write_text(doc,encoding="utf8")

if __name__ == "__main__":
    main()
