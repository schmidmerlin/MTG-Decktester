import json,random,time,traceback
from multiprocessing import Pool
from dual import Four,PLANS
def game(j):
 seed=25100000+8*(j//4)+j%4
 # Independently weighted random opponents; schedule persisted and reusable.
 pod=random.Random(26000000+j).choices(list(PLANS),weights=[v[0] for v in PLANS.values()],k=3)
 begin=time.perf_counter()
 try:
  t=Four(seed,pod);t.stop_on_pilot_loss=True;t.roundtrip()
  return dict(seed=seed,pod=pod,seat=t.g.seat,outcome='win' if t.winner==0 else 'loss' if t.winner not in (None,-1) else 'draw' if t.winner==-1 else 'limit',winner=t.winner,round=t.round,route=t.reason,seconds=time.perf_counter()-begin,events=t.log)
 except Exception:return dict(seed=seed,pod=pod,outcome='error',error=traceback.format_exc())
if __name__=='__main__':
 with open('aragorn06.jsonl','x') as f,Pool(4) as p:
  for r in p.imap(game,range(300)):
   f.write(json.dumps(r)+'\n');f.flush()
 print('Completed 300 starts')
