"""Archive a completed run and publish a separate static report copy."""
import argparse,csv,gzip,html,json,re,shutil
from pathlib import Path
from compact_randomswap import compact

def main():
 p=argparse.ArgumentParser()
 for n in ('run','dest','pages'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();cfg=json.loads((a.run/'run.json').read_text())
 if cfg['status']!='finished':raise ValueError('Incomplete run')
 a.dest.mkdir(parents=True,exist_ok=False);a.pages.mkdir(parents=True,exist_ok=False)
 for name in ('run.json','selection.json','blocks.json'):shutil.copy2(a.run/name,a.dest/name)
 for f in (a.run/'report').iterdir():
  if f.is_file():shutil.copy2(f,a.dest/f.name)
 regression=a.run/'regression'
 if regression.exists():
  shutil.copytree(regression,a.dest/'regression')
  model=json.loads((regression/'regression.json').read_text())
  tags={c['card']:c['tag'] for c in model['cards']}
  with (a.dest/'cards.csv').open(newline='') as f:
   reader=csv.DictReader(f);fields=list(reader.fieldnames);rows=list(reader)
  for row in rows:row['model_tag']=tags.get(row['card'],'Unassessed')
  with (a.dest/'cards.csv').open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=fields+['model_tag']);writer.writeheader();writer.writerows(rows)
  page=a.dest/'report.html';s=page.read_text()
  s=s.replace('</tr></thead>','<th tabindex="0">Model tag</th></tr></thead>',1)
  def add_tag(m):
   name=html.unescape(m.group(1));tag=tags.get(name,'Unassessed')
   return m.group(0).replace('</tr>','<td>'+html.escape(tag)+'</td></tr>')
  s=re.sub(r'<tr style="background:[^"]+"><td>.*?data-card="([^"]+)".*?</tr>',add_tag,s)
  s=s.replace('<h1>', '<p>Model tags are provisional regularised associations. They do not establish individual card effects. <a href="regression/regression.csv">Regression details</a></p><h1>',1)
  page.write_text(s)
 raw=a.dest/'raw';raw.mkdir()
 with (a.run/'games.jsonl').open() as f:
  index=0
  while True:
   lines=[f.readline() for _ in range(4800)];lines=[l for l in lines if l]
   if not lines:break
   with gzip.open(raw/f'games-{index:02d}.jsonl.gz','wt',encoding='utf8',compresslevel=6) as out:
    for line in lines:out.write(json.dumps(compact(json.loads(line)),ensure_ascii=False,separators=(',',':'))+'\n')
   index+=1
 intro=f"""<h2>Block threshold 2 · complete B4 run</h2>
<p>{cfg['games_completed']} attempts, {cfg['blocks']} blocks. Ten swaps per block, land count preserved.
Rotate the complete deck after an average of two natural draws per added card.
Prioritise cards below Drawn 100 or T4 40; fill remaining slots randomly.
Every block is capped at 300 games. Limits and errors are reported separately.
This is a new cohort. Previous reports remain separate.</p>
<p><a href="run.json">Run configuration and coverage</a> · <a href="blocks.json">Block history</a> ·
<a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-block-threshold-pilot/report.html">Threshold pilot</a> ·
<a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-rotating-exploratory/report.html">Earlier rotating run</a> ·
<a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-expanded-exploratory/report.html">Earlier fixed run</a></p>"""
 for root in (a.dest,a.pages):
  if root==a.pages:
   if (a.dest/'regression').exists():shutil.copytree(a.dest/'regression',root/'regression')
   for f in a.dest.iterdir():
    if f.is_file():shutil.copy2(f,root/f.name)
  page=root/'report.html';s=page.read_text()
  s=s.replace('<h1>',intro+'<h1>',1)
  page.write_text(s)
 (a.dest/'README.md').write_text(f"""# Aragorn B4 block exploration

{cfg['games_completed']} attempts, {cfg['blocks']} blocks, target mean Drawn 2.
All 82 testboard cards must reach Drawn N ≥ 100 and T4 N ≥ 40.
The run uses ten random swaps preserving land count, with uniform priority for
undercovered cards and random covered fillers. No outcome-based selection.
See run.json for exact configuration, block history and selection.json for lists.
Raw report-relevant game records are in raw/*.jsonl.gz.
Previous cohorts remain separate. No deck changes are approved.

Reproduce with `python projects/aragorn/tests/run_block_exploratory.py --out /tmp/aragorn-block2 --workers 8 --batch 4 --threshold 2 --max-games 20000`.
""")
if __name__=='__main__':main()
