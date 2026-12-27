"""Publish classifications alongside the unchanged results of a named cohort."""
import argparse,csv,html,json,re,shutil
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 for n in ('base','classification','out','pages'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=False);a.pages.mkdir(parents=True,exist_ok=False)
 with (a.classification/'classification.csv').open(newline='') as f:
  lookup={r['card']:r for r in csv.DictReader(f)}
 meta=json.loads((a.classification/'summary.json').read_text())
 for root in (a.out,a.pages):
  for n in ('run.json','blocks.json','selection.json','sources.csv','composition.csv','summary.json'):
   shutil.copy2(a.base/n,root/n)
  for n in ('classification.csv','shortlist.csv'):
   if (a.classification/n).exists():shutil.copy2(a.classification/n,root/n)
  shutil.copy2(a.classification/'summary.json',root/'classification_summary.json')
  with (a.base/'cards.csv').open(newline='') as f:
   reader=csv.DictReader(f);fields=list(reader.fieldnames);rows=list(reader)
  extra=['effect_pp','lo90','hi90','lo95','hi95','changed_blocks','absent_games','metric_review']
  for row in rows:
   c=lookup.get(row['card'],{})
   row['model_tag']=c.get('tag','Unassessed')
   for k in extra:row[k]=c.get(k,'')
  with (root/'cards.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields+extra);w.writeheader();w.writerows(rows)
  s=(a.base/'report.html').read_text()
  s=s.replace('href="regression/regression.csv"','href="classification.csv"')
  s=s.replace('>Regression details<','>Classification details<')
  s=s.replace('<th tabindex="0">Model tag</th>',
     '<th tabindex="0">Tag</th><th tabindex="0">Changed blocks</th><th tabindex="0">Absent games</th><th tabindex="0">Metric review</th>')
  def change(m):
   n=html.unescape(m.group(1));c=lookup.get(n,{})
   vals=[c.get('tag','Unassessed'),c.get('changed_blocks',''),c.get('absent_games',''),c.get('metric_review','')]
   row=re.sub(r'<td>[^<]*</td></tr>$','',m.group(0))
   return row+''.join('<td>'+html.escape(str(v))+'</td>' for v in vals)+'</tr>'
  s=re.sub(r'<tr style="background:[^"]+">.*?data-card="([^"]+)".*?</tr>',change,s)
  intro="""<h2>Revised classification · same B4 sample</h2>
<p>Sideboard uses 90% bootstrap stability intervals for exploratory tags. Mainboard uses 95% and requires at least 100 absence games. Both require 100 Drawn, 40 T4 and 20 changed blocks. Thresholds are provisional. Played, Drawn and T4 are shown separately. Metric review flags opposing interval directions relative to pooled metric medians.</p>
<p><a href="classification_summary.json">Method and counts</a> · <a href="classification.csv">All classifications</a> · <a href="shortlist.csv">Exploratory pair shortlist</a> · <a href="analysis.md">Interpretation</a></p>"""
  s=s.replace('<h1>',intro+'<h1>',1)
  (root/'report.html').write_text(s)
  (root/'analysis.md').write_text("""# Revised classification of the B4 block-2 sample

No new games were played. The 4,276-game cohort is unchanged. The revised
regularised model uses 300 whole-block bootstrap repeats. Its practical
threshold is 0.7265 percentage points at a model reference WR of 17.61%.

Testboard: 2 Strong (Force of Will, Gamble), 1 Weak (Boros Charm), 79 Uncertain.
Mainboard: 63 Uncertain, 36 Unassessed, no Strong or Weak. Commander remains
Unassessed. Twelve mainboard cards were never removed, and 24 further cards
failed the changed-block or absence-game requirements.

The 90% interval is an exploratory screen for testboard cards. Mainboard
requires a 95% interval and actual removal exposure. The model produced 66
pair contrasts above the 90% screening threshold and zero pairs meeting the
95% plus Weak-out requirement. These pairs are not approved swaps.

The three conditional metrics are visible for every card. No card triggered
the conservative opposing-interval review flag. This does not prove the
metrics agree. The flag compares each metric with its pooled card median.

Regularisation, adaptive selection, many comparisons and interactions limit
interpretation. Intervals describe bootstrap stability, not calibrated causal
confidence. High Situationality and manual overrides require separate review.

[Original report](https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-block2-full/report.html)
""")
if __name__=='__main__':main()
