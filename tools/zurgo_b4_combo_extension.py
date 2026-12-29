"""Extend the paired combo cohort to 500 jointly valid seeds."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from projects.zurgo.run_b4_individual_grid import play
p=Path('/tmp/zurgo-b4-combinations-20261230')
v=json.loads((p/'variants.json').read_text())
seeds=[(4500000000+i,i%4) for i in range(500,520)]
with ProcessPoolExecutor(max_workers=8) as ex,(p/'extension.jsonl').open('x') as f:
 for variant,rows in zip(v,ex.map(play,v,[seeds]*len(v))):
  for r in rows:
   if r['outcome']=='error':raise RuntimeError(r['error'])
   f.write(json.dumps(dict(variant=variant['id'],**r))+'\n')
