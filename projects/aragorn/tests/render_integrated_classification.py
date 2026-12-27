"""Render chat-authored judgments combining card roles and observed metrics."""
import argparse,csv,html,json,re,shutil
from pathlib import Path
from collections import Counter

def main():
 p=argparse.ArgumentParser()
 for n in ('base','ratings','out','pages'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();ratings=json.loads(a.ratings.read_text());lookup={r['card']:r for r in ratings}
 with (a.base/'cards.csv').open(newline='') as f:
  rd=csv.DictReader(f);fields=list(rd.fieldnames);rows=list(rd)
 expected={r['card'] for r in rows if r['origin']!='Commander'}
 if set(lookup)!=expected:raise ValueError('Ratings must cover the complete non-commander pool')
 if any(r['tag'] not in ('Strong','Uncertain','Weak') or not r['reason'].strip() for r in ratings):
  raise ValueError('Each judgment needs a valid tag and reason')
 for root in (a.out,a.pages):
  root.mkdir(parents=True,exist_ok=False)
  for n in ('run.json','blocks.json','selection.json','sources.csv','composition.csv','summary.json'):
   shutil.copy2(a.base/n,root/n)
  shutil.copy2(a.ratings,root/'qualitative_ratings.json')
  extra=['qualitative_tag','qualitative_reason','high_situationality']
  with (root/'cards.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields+extra);w.writeheader()
   for row in rows:
    r=lookup.get(row['card'],{})
    row.update(qualitative_tag=r.get('tag','Unassessed'),qualitative_reason=r.get('reason','Commander, separat bewertet.'),
               high_situationality='Yes' if r.get('high_situationality') else '')
    w.writerow(row)
  s=(a.base/'report.html').read_text()
  start=s.index('</style>')+len('</style>');end=s.index('<h1>',start)
  intro="""<h1>Aragorn · Integrated B4 assessment</h1>
<p>Chat-authored judgments combine card mechanics, deck roles and the three
observed win rates with their sample sizes. This is a retrospective review of
the same B4 sample. No new games were played. Previous model tags remain in CSV
as model_tag for historical comparison only.</p>
<p>Strong = convincing contribution supported by role and available evidence.
Uncertain = mixed evidence, limited samples or context dependence. Weak = poor
performance with no convincing functional justification relative to alternatives.
High Situationality is a separate flag.</p>
<p><a href="qualitative_ratings.json">Judgments and reasons</a> · <a href="run.json">Run configuration</a> ·
<a href="blocks.json">Block history</a> · <a href="cards.csv">Full CSV</a> ·
<a href="sources.csv">Access sources</a> · <a href="summary.json">Summary</a> ·
<a href="selection.json">Variants</a> · <a href="composition.csv">Composition</a></p>
<p><a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-block2-full/report.html">Original B4 sample</a> ·
<a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-block2-classification/report.html">Previous statistical classification</a> ·
<a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-qualitative/report.html">Previous role-only review</a></p>"""
  s=s[:start]+intro+s[end+len('<h1>Aragorn · Exploratory swaps</h1>'):]
  s=s.replace('<th tabindex="0">Model tag</th>',
   '<th tabindex="0">Qualitative tag</th><th tabindex="0">High situationality</th><th tabindex="0">Reason</th>')
  def change(m):
   r=lookup.get(html.unescape(m.group(1)),{})
   row=re.sub(r'<td>[^<]*</td></tr>$','',m.group(0))
   vals=[r.get('tag','Unassessed'),'Yes' if r.get('high_situationality') else '',r.get('reason','Commander, separat bewertet.')]
   return row+''.join('<td>'+html.escape(v)+'</td>' for v in vals)+'</tr>'
  s=re.sub(r'<tr style="background:[^"]+"><td>.*?data-card="([^"]+)".*?</tr>',change,s)
  (root/'report.html').write_text(s)
 print(Counter((r['origin'],r['tag']) for r in ratings))
if __name__=='__main__':main()
