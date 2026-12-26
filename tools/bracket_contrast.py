"""Build a single-table Bracket Contrast report from compatible per-game JSONL."""
import argparse
import csv
import html
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

METRICS = ("drawn", "played", "t4")


def wilson(w, n):
    if not n:
        return None, None
    z = 1.96
    p = w / n
    d = 1 + z*z/n
    mid = (p + z*z/(2*n))/d
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return 100*(mid-half), 100*(mid+half)


def read(path):
    outcomes, stats, seen, conditions = Counter(), {}, set(), None
    for line in path.read_text(encoding="utf8").splitlines():
        if not line.strip():
            continue
        g = json.loads(line)
        if g["seed"] in seen:
            raise ValueError("Duplicate seed")
        seen.add(g["seed"])
        outcomes[g["outcome"]] += 1
        meta = g.get("swap_log")
        if meta:
            if conditions is None:
                conditions = meta["conditions"]
                names = set(meta["deck_slots"])
            if conditions != meta["conditions"] or names != set(meta["deck_slots"]):
                raise ValueError("Mixed conditions or deck variants")
        if g["outcome"] not in ("win", "loss", "draw"):
            continue
        if not meta or set(g["records"]) != names:
            raise ValueError("Missing card records")
        win = int(g["outcome"] == "win")
        for name, rec in g["records"].items():
            row = stats.setdefault(name, {m: [0, 0] for m in METRICS})
            a = rec["access"]
            natural = bool(a and (a[1] in ("opening", "turn") or str(a[1]).startswith("engine:")))
            for m, used in (("drawn", natural), ("played", rec["played"] is not None),
                            ("t4", natural and a[0] <= 4)):
                if used:
                    row[m][0] += 1
                    row[m][1] += win
    if conditions is None:
        raise ValueError("No valid metadata")
    valid = sum(outcomes[k] for k in ("win", "loss", "draw"))
    if not valid:
        raise ValueError("No valid games")
    return dict(conditions=conditions, outcomes=dict(outcomes), valid=valid,
                base=100*outcomes["win"]/valid, stats=stats, seeds=seen)


def effect_scales(a, b):
    """Sample SD across cards eligible in both brackets, separately by metric."""
    result = {}
    for m in METRICS:
        names = [n for n in sorted(a["stats"])
                 if all(g["stats"][n][m][0] >= 20 for g in (a, b))]
        result[m] = {}
        for label, g in (("b3", a), ("b4", b)):
            effects = [100*g["stats"][n][m][1]/g["stats"][n][m][0] - g["base"]
                       for n in names]
            sd = statistics.stdev(effects) if len(effects) >= 2 else None
            result[m][label] = dict(sd_pp=sd if sd and sd > 1e-12 else None, cards=len(names))
    return result


def contrast(a, b):
    if a["conditions"]["deck_sha256"] != b["conditions"]["deck_sha256"]:
        raise ValueError("Different decks")
    if set(a["stats"]) != set(b["stats"]):
        raise ValueError("Different card sets")
    scales = effect_scales(a, b)
    rows = []
    for name in sorted(a["stats"]):
        row = {"card": name}
        for m in METRICS:
            effects = []
            for label, group in (("b3", a), ("b4", b)):
                n, w = group["stats"][name][m]
                wr = 100*w/n if n else None
                lo, hi = wilson(w, n)
                effect = wr-group["base"] if wr is not None else None
                row.update({f"{m}_{label}_{k}": v for k, v in
                            dict(n=n, wins=w, wr=wr, ci_low=lo, ci_high=hi, effect=effect).items()})
                scale = scales[m][label]["sd_pp"]
                standardized = effect / scale if n >= 20 and scale and effect is not None else None
                row[f"{m}_{label}_standardized"] = standardized
                effects.append(standardized)
            row[m+"_abs"] = abs(effects[0] - effects[1]) if all(x is not None for x in effects) else None
        row["coverage_target_met"] = all(group["stats"][name]["drawn"][0] >= 100 and
                                        group["stats"][name]["t4"][0] >= 40 for group in (a, b))
        rows.append(row)
    return rank_rows(rows)


def rank_rows(rows):
    for m in METRICS:
        for row in rows:
            row.pop(m+"_rank", None)
        ordered = sorted((r for r in rows if r[m+"_abs"] is not None),
                         key=lambda r: -r[m+"_abs"])
        previous = None
        for i, row in enumerate(ordered, 1):
            value = round(row[m+"_abs"], 10)
            if value != previous:
                rank = i
                previous = value
            row[m+"_rank"] = rank
    for row in rows:
        ranks = [row.get(m+"_rank") for m in METRICS]
        row["rank_sum"] = sum(ranks) if all(ranks) else None
    return sorted(rows, key=lambda r: (r["rank_sum"] is None, r["rank_sum"] or 0, r["card"]))


def effect_colour(value):
    """Diverging colour scale, symmetric about zero; saturate at ±3 SD."""
    strength = min(abs(value) / 3, 1)
    target = (145, 208, 157) if value > 0 else (239, 151, 151)
    rgb = tuple(round(255 + (channel - 255) * strength) for channel in target)
    return "#%02x%02x%02x" % rgb


def render(rows, a, b):
    esc = lambda x: html.escape(str(x), quote=True)
    cols = [("rank_sum", "Rank Sum"), ("card", "Card")]
    for m, label in zip(METRICS, ("Drawn", "Played", "T4")):
        cols.extend([(m+"_b3_standardized", label+" B3 std."), (m+"_b4_standardized", label+" B4 std."),
                     (m+"_abs", label+" Abs.")])
    heads = "".join("<th><button>"+esc(label)+" ↕</button></th>" for _, label in cols)
    body = []
    for row in rows:
        cells = []
        for key, _ in cols:
            v = row.get(key)
            if v is None:
                cells.append("<td data-empty='1'></td>")
            else:
                label = (f"{v:+.2f}" if key.endswith("_standardized") else
                         f"{v:.2f}" if key.endswith("_abs") else str(v))
                style = (" style='background-color:"+effect_colour(v)+"'" if key.endswith("_standardized") else "")
                cells.append("<td data-value='"+esc(v)+"'"+style+">"+esc(label)+"</td>")
        body.append("<tr>"+"".join(cells)+"</tr>")
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Bracket Contrast</title><style>html{-webkit-text-size-adjust:none;text-size-adjust:none}
body{width:max-content;min-width:calc(100% - 48px);margin:24px}
table{min-width:100%}

body{font:15px system-ui;margin:24px;color:#202124}table{border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{border:1px solid #ccd0d5;padding:6px 9px;white-space:nowrap;text-align:right}
th{background:#eee;position:sticky;top:0}button{border:0;background:transparent;cursor:pointer;font:inherit;font-weight:600}
.scroll{overflow:visible;max-height:none;width:max-content;min-width:100%}</style><h1>Bracket Contrast</h1>""" + (
        f"<p>B3 {a['base']:.1f}% (N={a['valid']}) · B4 {b['base']:.1f}% (N={b['valid']})</p>"
        "<p>Standardized effect = (card WR − bracket deck WR) / SD of eligible card effects in that bracket and metric. "
        "Abs. = |B3 std. − B4 std.|. "
        "Rank Sum adds the three descending absolute-effect ranks. Lower is better.</p>"
        "<p class='legend'>Standardized effects: <span style='background:#ef9797'>−3 or less</span> · "
        "<span style='background:#fff'>0</span> · <span style='background:#91d09d'>+3 or more</span>. "
        "Red = negative, green = positive. Abs. is uncoloured.</p>"
        "<p>Exploratory ranks require N ≥ 20 per metric and bracket. "
        "Small samples and multiple comparisons limit interpretation. "
        "The contrast measures differences in standardized effects, including sign reversals.</p>"
        "<div class='scroll'><table><thead><tr>"+heads+"</tr></thead><tbody>"+"".join(body)+
        """</tbody></table></div><script>
let last=0, asc=true;
document.querySelectorAll('th button').forEach((btn,i)=>btn.onclick=()=>{
 asc=last===i?!asc:true;last=i;
 const body=document.querySelector('tbody');
 const rows=Array.from(body.rows);
 rows.sort((a,b)=>{
  const x=a.cells[i],y=b.cells[i];
  if(x.dataset.empty||y.dataset.empty)return x.dataset.empty===y.dataset.empty?0:x.dataset.empty?1:-1;
  const u=x.dataset.value,v=y.dataset.value;
  const d=i===1?u.localeCompare(v):Number(u)-Number(v);
  return asc?d:-d;
 });
 rows.forEach(r=>body.appendChild(r));
});
</script></html>""")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--b3", required=True, type=Path)
    p.add_argument("--b4", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--b3-adapter", type=Path,
                   help="Verify a B3 adapter fingerprint derived from the shared B4 code")
    args = p.parse_args()
    a, b = read(args.b3), read(args.b4)
    if a["conditions"]["bracket"] != "B3" or b["conditions"]["bracket"] != "B4":
        raise ValueError("Expected B3 and B4")
    expected = b["conditions"]["code_sha256"]
    if args.b3_adapter:
        expected = hashlib.sha256((expected + args.b3_adapter.read_text(encoding="utf8")).encode()).hexdigest()
    if a["conditions"]["code_sha256"] != expected:
        raise ValueError("Incompatible engine fingerprints")
    rows = contrast(a, b)
    args.out.mkdir(parents=True, exist_ok=False)
    info = {label: {k: v for k, v in group.items() if k not in ("stats", "seeds")}
            for label, group in (("B3", a), ("B4", b))}
    info["shared_seeds"] = len(a["seeds"] & b["seeds"])
    info["effect_scales"] = effect_scales(a, b)
    info["method"] = "standardized-effect-difference-v2"
    from bracket_contrast_views import render as render_views
    summary = dict(runs=info, cards=rows)
    (args.out/"report.html").write_text(render_views(summary), encoding="utf8")
    (args.out/"summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    fields = sorted({k for row in rows for k in row})
    with (args.out/"cards.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    main()
