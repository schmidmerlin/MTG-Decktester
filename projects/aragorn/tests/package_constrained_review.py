"""Publish a constrained cohort with chat-authored judgments and raw archive."""
import argparse,csv,gzip,html,json,re,shutil
from collections import Counter
from pathlib import Path
from compact_randomswap import compact

ROOT=Path(__file__).resolve().parents[3]

def main():
 p=argparse.ArgumentParser()
 for n in ('run','judgments','previous','dest','pages'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();cfg=json.loads((a.run/'run.json').read_text())
 if cfg['status']!='finished':raise ValueError('Incomplete cohort')
 judgments=json.loads(a.judgments.read_text());previous={r['card']:r for r in json.loads(a.previous.read_text())}
 with (a.run/'report/cards.csv').open(newline='') as f:
  reader=csv.DictReader(f);fields=list(reader.fieldnames);rows=list(reader)
 expected={r['card'] for r in previous.values() if r['tag']=='Uncertain'}
 if set(judgments)!=expected:raise ValueError('Incomplete judgment coverage')
 if set(judgments)-{r['card'] for r in rows}:raise ValueError('Unknown cards')
 for root in (a.dest,a.pages):
  root.mkdir(parents=True,exist_ok=False)
  for n in ('run.json','selection.json','blocks.json'):shutil.copy2(a.run/n,root/n)
  for n in ('sources.csv','composition.csv','summary.json'):shutil.copy2(a.run/'report'/n,root/n)
  shutil.copy2(a.judgments,root/'judgments.json')
  extra=['assessment','assessment_status','recommendation','reason','in_blocks','out_blocks','out_games']
  for row in rows:
   n=row['card'];j=judgments.get(n);old=previous.get(n,{})
   row.update(assessment=j['tag'] if j else old.get('tag','Unassessed'),
     assessment_status='Reviewed' if j else 'Carried',reason=j['reason'] if j else old.get('reason','Commander'),
     recommendation=('Proposed pool exclusion' if j and j['tag']=='Weak' else
       'Keep protected' if j and j['action']=='Keep in main' else
       'Keep priority' if j and j['action']=='Priority in' else 'Continue review' if j else ''),
     in_blocks=cfg['in_counts'].get(n,{}).get('blocks',''),
     out_blocks=cfg['out_counts'].get(n,{}).get('blocks',''),
     out_games=cfg['out_counts'].get(n,{}).get('games',''))
  with (root/'cards.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields+extra);w.writeheader();w.writerows(rows)
  by={r['card']:r for r in rows}
  import sys
  sys.path.insert(0,str(ROOT/'tools'))
  from render_report_shell import render_run
  description=(f"{cfg['games_completed']} attempts, {cfg['blocks']} blocks. "
               "Constrained swap results. Earlier cohorts remain separate. "
               "Assessments and recommendations do not change the deck.")
  (root/'report.html').write_text(render_run(root,'B4',
      'Aragorn · B4 constrained swaps',description),encoding='utf8')
 raw=a.dest/'raw';raw.mkdir()
 with (a.run/'games.jsonl').open() as f:
  index=0
  while True:
   lines=[f.readline() for _ in range(4800)];lines=[x for x in lines if x]
   if not lines:break
   with gzip.open(raw/f'games-{index:02d}.jsonl.gz','wt',encoding='utf8') as out:
    for l in lines:out.write(json.dumps(compact(json.loads(l)),ensure_ascii=False,separators=(',',':'))+'\n')
   index+=1
 (a.dest/'README.md').write_text('# Constrained B4 run\n\nFour swaps per block. See run.json for coverage, judgments.json for chat-authored assessment, and raw/ for compact game records. Previous cohorts remain separate. No deck changes approved.\n')
 print(Counter(j['tag'] for j in judgments.values()))
if __name__=='__main__':main()
