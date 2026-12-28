"""Render the colour audit and an in-depth review of the role prototype."""
import argparse
import csv
import json
from pathlib import Path
from render_role_prototype import table, esc

def load(p):
    with p.open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def pp(v):
    return f"{float(v)*100:+.1f}" if v != "" else "—"

def pct(v):
    return f"{float(v)*100:.1f}%" if v != "" else "—"

def interval(r):
    return pp(r["lower_95"])+" to "+pp(r["upper_95"]) if r["lower_95"] != "" else "—"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    a=p.parse_args()
    d=a.directory
    reg=json.loads((d/"registry.json").read_text())
    colors=load(d/"color_contexts.csv")
    by_name={r["context"]:r for r in colors}
    residual=load(d/"heldout_residuals.csv")
    joint=load(d/"heldout_joint_roles.csv")
    creatures=sorted((n,v) for n,v in reg.items() if "Creature" in v["types"])
    def color_row(r):
        return (r["context"],r["present_games"],r["absent_games"],pct(r["present_wr"]),
                pct(r["absent_wr"]),pp(r["residual_difference"]),interval(r))
    def role_row(r):
        return (r["focal"],r["board"],r["present_games"],r["absent_games"],
                pct(r["present_wr"]),pct(r["absent_wr"]),pp(r["residual_difference"]),interval(r))
    def joint_row(r):
        return (r["focal"],r["board_a"],r["board_b"],
            "/".join(r["games_"+i] for i in ("00","01","10","11")),
            "/".join(pct(r["wr_"+i]) for i in ("00","01","10","11")),
            pp(r["residual_interaction"]),interval(r))
    supported=[r for r in residual if min(int(r["present_games"]),int(r["absent_games"]))>=200
               and r["focal"]!=r["board"]]
    ordered=sorted(supported,key=lambda r:float(r["residual_difference"]))
    js=[r for r in joint if min(int(r["games_"+i]) for i in ("00","01","10","11"))>=200]
    js.sort(key=lambda r:float(r["residual_interaction"]))
    doc="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 colour and role review</title>
<style>html{-webkit-text-size-adjust:100%}body{font:16px/1.5 system-ui,sans-serif;color:#202936;margin:32px;background:#fafbfc}h1,h2,h3{color:#17365a}table{border-collapse:collapse;background:white;font-size:14px}th,td{border:1px solid #cbd5e1;padding:6px 10px;text-align:left}th{background:#dce9f4;cursor:pointer}tr:nth-child(even){background:#f1f5f9}input{padding:7px;width:260px}a{color:#17578e}code{background:#e5e7eb;padding:2px 4px}</style>
<h1>Aragorn B4 · colour and role review</h1>
<p>Existing 5,000-game sample. 4,994 valid outcomes, 53,822 first casts. No new simulations or deck changes.</p>
<h2>Reading the results</h2>
<p>Colour means the front-face spell colour used by the pilot. W/U/B/R/G mean white/blue/black/red/green. C means colourless. A multicoloured spell appears in each applicable colour row. Mana production and colour identity are shown separately where relevant.</p>
<p>Colour contrasts compare a first cast with Aragorn already on the battlefield against a first cast without him. The baseline accounts for card, turn, spell number, creature count, power and lands. Predictions use five game-level folds across all valid games. Residual differences are in percentage points. Intervals cluster by game and have no multiple-comparison correction. Neither this nor the role analysis measures a causal effect.</p>
<h2>Aragorn and spell colours</h2>
<p>Aragorn triggers on casting spells, including noncreatures. White creates a Soldier, blue scries 2, red deals 3 to an opponent, green gives a target creature +4/+4. A creature's presence alone does not trigger him. The comparisons below count opportunities from first casts with Aragorn present, rather than verified trigger resolutions.</p>"""
    ch=["Context","With games","Without games","With WR","Without WR","Residual Δ (pp)","95% interval (pp)"]
    doc+=table(ch,[color_row(r) for r in colors[:12]],"colours")
    doc+="""<h2>Board colours when Aragorn is cast</h2><p>These are colours of creatures already on the board when Aragorn is first cast. They may indicate board development. They do not themselves trigger Aragorn.</p>"""
    doc+=table(ch,[color_row(r) for r in colors if r["context"].startswith("commander cast /")],"boardcol")
    doc+="""<h2>Every creature</h2><p>Printed colour and colour identity are separate from mana production. For example, Avacyn's Pilgrim is green and makes white mana. The comparison is the same creature cast with versus without Aragorn. The commander has no such comparison.</p>"""
    cr=[]
    for n,v in creatures:
        r=by_name.get("creature cast: "+n+" / commander present")
        cr.append((n,"".join(v["colors"]) or "C","".join(v["color_identity"]) or "C",
                   str(v["mana_output"] or ""),r["present_games"] if r else "—",
                   r["absent_games"] if r else "—",pct(r["present_wr"]) if r else "—",
                   pct(r["absent_wr"]) if r else "—",pp(r["residual_difference"]) if r else "—",
                   interval(r) if r else "—"))
    doc+=table(["Creature","Colour","Identity","Mana output","With games","Without games","With WR","Without WR","Residual Δ (pp)","95% interval"],cr,"creatures")
    doc+="""<h2>Strong and weak role associations</h2>
<p>The preceding role report used the later 3,000 games for these residual contrasts, after training on the first 2,000. These tables rank contrasts with at least 200 distinct games on each side. The same underlying cards can appear under several tags. Ranking many comparisons favours extreme estimates.</p>"""
    rh=["Focal cast","Board role","Present games","Absent games","Present WR","Absent WR","Residual Δ (pp)","95% interval"]
    doc+="<h3>Highest residual contrasts</h3>"+table(rh,[role_row(r) for r in ordered[-6:][::-1]],"strong")
    doc+="<h3>Lowest residual contrasts</h3>"+table(rh,[role_row(r) for r in ordered[:6]],"weak")
    doc+="""<h2>Two board roles together</h2><p>Board A and B are roles present before the focal cast. Games and win rates are in 00/01/10/11 order. The interaction subtracts the two individual residual differences from the joint difference. A high win rate with both roles can coexist with a zero or negative interaction. These are observational four-cell contrasts.</p>"""
    jh=["Focal cast","Board A","Board B","Games 00/01/10/11","WR 00/01/10/11","Interaction (pp)","95% interval"]
    doc+="<h3>Highest and lowest supported interactions</h3><p>At least 200 games in each cell. Overlapping roles and the many comparisons limit interpretation.</p>"
    doc+=table(jh,[joint_row(r) for r in js[:3]+js[-3:][::-1]],"joint")
    doc+="""<h2>Middle of the ranking</h2><p>Selected moderate or near-zero contrasts illustrate why raw win rates and adjusted differences can disagree. These are examples for review, not a separate validation set.</p>"""
    picks={("commander","draw"),("commander","mana_creature"),("tutor","engine"),
           ("counter","draw"),("draw","mana_creature"),("draw","tokens"),
           ("intruder","variable_mana_creature"),("intruder","mana_creature")}
    doc+=table(rh,[role_row(r) for r in residual if (r["focal"],r["board"]) in picks],"middle")
    doc+="""<h2>Qualitative interpretation</h2>
<h3>Finishing and board development</h3>
<p>Finishers cast with engines, combat support or token producers show the largest positive residual contrasts. These tags overlap and a developed board makes a finisher both castable and effective. The engine and combat rows do not establish independent benefits. The finisher / mana creature / token producer joint contrast is −0.1 pp (−11.0 to +10.9), despite the high raw win rate with both. This is consistent with board development explaining much of the pattern.</p>
<h3>Weak associations</h3>
<p>Variable-output mana creatures cast with early mana creatures on board show a −4.3 pp contrast, with an interval reaching approximately zero. These contexts can reflect overlapping ramp, timing and mana availability. They do not establish that early dorks harm later dorks. Intruder Alarm with token producers is also weak and imprecise. The available evidence does not justify cuts.</p>
<h3>Aragorn and colour</h3>
<p>Red creature spells cast with Aragorn present show a +5.9 pp residual contrast (+3.6 to +8.1). The deck has few red creatures, including Jetmir, Samut and Professional Face-Breaker. Jetmir and Samut show positive individual contrasts, while Face-Breaker is negative. Their different jobs and sequencing make a universal red-creature bonus implausible. Aragorn's red trigger deals damage, but the logs cannot attribute wins to it.</p>
<p>White creatures already present when Aragorn is cast show +3.1 pp (+0.6 to +5.6). Green is +3.0 pp (−0.1 to +6.1). These are board-state associations before the commander enters. White and green often overlap with token makers, ramp and combat support.</p>
<h3>What the middle suggests</h3>
<p>Aragorn with draw permanents has a modest positive association (+5.4 pp), while mana creatures generally are near zero (+0.9 pp). This suggests examining whether a draw engine sustains subsequent multicolour casts. It does not show that adding a draw engine improves the deck.</p>
<p>Tutors with engines (+4.7 pp) may indicate access to relevant pieces or simply a developed game. Counters with draw (+3.4 pp) are uncertain. Draw with mana creatures (−1.0 pp) and draw with token producers (−2.4 pp) are close to zero after adjustment. Draw engines and one-shot draw are mixed in the same tag. Separating repeatable draw from one-shot draw would be a useful next refinement.</p>
<p>Intruder Alarm with variable-output mana creatures is a plausible mechanism worth examining (+10.6 pp in the earlier split), but only 119 present games versus 370 absent games. Bloom Tender depends on board colours, Heronblade on power, and Selvala on greatest power and an activation cost. Track actual untaps and mana spent before treating the association as a working combo.</p>
<h3>Limits and next decisions</h3>
<p>Token producers are recorded, actual tokens are not. Opponent permanents, ability use and exact removal timing are unavailable. Card colours and roles are fixed attributes, and casting is selected by the pilot. A controlled swap can test deck-level impact. For a specific synergy, use four controlled conditions where feasible and compare their interaction. The A/B table describes board roles and performs no swaps.</p>
<h2>Data</h2><p><a href="registry.json">Colour registry</a> · <a href="color_contexts.csv">Colour contexts</a> · <a href="heldout_residuals.csv">All role contrasts</a> · <a href="heldout_joint_roles.csv">All joint contrasts</a></p>
<script>
function filterTable(id,q){for(const r of document.querySelectorAll('#'+id+' tbody tr'))r.style.display=r.textContent.toLowerCase().includes(q.toLowerCase())?'':'none'}
for(const t of document.querySelectorAll('table'))for(const [i,h] of [...t.tHead.rows[0].cells].entries()){
let dir=1;function sort(){let rows=[...t.tBodies[0].rows];rows.sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return dir*(x.trim()&&y.trim()&&Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))});rows.forEach(r=>t.tBodies[0].appendChild(r));dir*=-1}h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}}
</script></html>"""
    (d/"report.html").write_text(doc,encoding="utf8")
if __name__=="__main__":
    main()
