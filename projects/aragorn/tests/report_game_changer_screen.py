"""Summarise a completed Game Changer screen without rerunning simulations."""
import argparse
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def metrics(c):
    n = c["paired"]
    d = (c["swap_only"] - c["baseline_only"]) / n if n else 0
    variance = ((c["swap_only"] + c["baseline_only"]) / n - d*d) / (n-1) if n > 1 else 0
    margin = 1.96 * math.sqrt(max(0, variance))
    return dict(paired_n=n, swap_wr=100*c["paired_wins"]/n if n else None,
                baseline_wr=100*c["baseline_wins"]/n if n else None,
                delta_pp=100*d, lo_pp=100*(d-margin), hi_pp=100*(d+margin))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    cfg = json.loads((a.run / "run.json").read_text())
    pairs = cfg["selection"]["pairs"]
    stats = cfg["pair_stats"]
    rows = []
    by_card = defaultdict(lambda: defaultdict(int))
    for pair, c in zip(pairs, stats):
        row = dict(incoming=pair["added"][0], outgoing=pair["removed"][0],
                   land_change=int(pair["incoming_land"])-int(pair["outgoing_land"]),
                   attempts=c.get("attempts", 0), **metrics(defaultdict(int, c)))
        rows.append(row)
        for k in ("paired", "paired_wins", "baseline_wins", "swap_only", "baseline_only"):
            by_card[row["incoming"]][k] += c.get(k, 0)
    cards = [dict(card=n, drawn=cfg["coverage"][n].get("drawn", 0),
                  t4=cfg["coverage"][n].get("t4", 0), **metrics(c))
             for n,c in by_card.items()]
    by_land = defaultdict(lambda: defaultdict(int))
    for pair, c in zip(pairs, stats):
        key = (pair["added"][0], int(pair["incoming_land"])-int(pair["outgoing_land"]))
        for k in ("paired", "paired_wins", "baseline_wins", "swap_only", "baseline_only"):
            by_land[key][k] += c.get(k, 0)
    strata = [dict(card=n, land_change=land, **metrics(c))
              for (n, land), c in by_land.items()]
    dest = a.run / "report"
    dest.mkdir(exist_ok=True)
    for name, data in (("gc_pairs", rows), ("gc_cards", cards), ("gc_cards_by_land", strata)):
        (dest / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
        with (dest / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    esc = html.escape
    def table(data, fields):
        return ("<table><thead><tr>" + "".join("<th>"+esc(label)+"</th>" for _,label in fields)
                + "</tr></thead><tbody>" + "".join("<tr>"+"".join(
                    "<td>"+esc(f"{r[k]:.1f}" if isinstance(r[k], float) else str(r[k]))+"</td>"
                    for k,_ in fields)+"</tr>" for r in data) + "</tbody></table>")
    section = ("<section><h2>Game Changer paired screen</h2>"
               "<p>Each pair has its own matched baseline. Land-changing swaps are flagged. "
               "Intervals are approximate paired 95% intervals and are exploratory.</p>"
               '<p><a href="gc_cards.csv">Card summary CSV</a> · <a href="gc_pairs.csv">All pairs CSV</a></p>')
    section += table(cards, [("card","Incoming"),("drawn","Drawn N"),("t4","T4 N"),
                             ("paired_n","Paired N"),("swap_wr","Swap WR %"),
                             ("baseline_wr","Baseline WR %"),("delta_pp","Δ pp"),
                             ("lo_pp","Low pp"),("hi_pp","High pp")])
    section += "<h3>Results by land change</h3>" + table(strata, [("card","Incoming"),
                 ("land_change","Land change"),("paired_n","Paired N"),("delta_pp","Δ pp"),
                 ("lo_pp","Low pp"),("hi_pp","High pp")])
    section += "<h3>All pairings</h3>" + table(rows, [("incoming","In"),("outgoing","Out"),
                  ("land_change","Land change"),("paired_n","Paired N"),("swap_wr","Swap WR %"),
                  ("baseline_wr","Baseline WR %"),("delta_pp","Δ pp"),
                  ("lo_pp","Low pp"),("hi_pp","High pp")]) + "</section>"
    (dest / "gc_section.html").write_text(section, encoding="utf8")
    print("Cards", len(cards), "pairs", len(rows), "paired games", sum(r["paired_n"] for r in rows))


if __name__ == "__main__":
    main()
