import argparse,json,hashlib,itertools,random
from dataclasses import asdict
from collections import Counter
from pathlib import Path
import b3,b4,schedule
from records import trace
from pilot import Pilot,load
ROOT=Path(__file__).resolve().parent
class B3(Pilot,b3.Table):pass
class B4(Pilot,b4.High):pass

def game(bracket,cards,seed,pod=None,seat=0,limit=30,scenario="reference",sampling="default"):
 if bracket not in ('B3','B4') or not 0<=seat<4 or limit<15:raise ValueError('invalid settings')
 cfg=b3.calibrated() if bracket=='B3' else b4.High.default_config()
 cfg.limit=limit
 if pod is None:
  pod=b3.sample_profiles(seed,cfg)[1:] if bracket=='B3' else [b4.plan(seed,i)['kind'] for i in range(3)]
 t=(B3 if bracket=='B3' else B4)(['pilot',*pod],seed,cfg)
 if bracket=='B4':t.setup()
 t.prepare(cards)
 order=[(j-seat)%4 for j in range(4)]
 for rnd in range(1,limit+1):
  t.round=rnd
  if bracket=='B4':t.begin_round()
  for i in order:
   if i not in t.live():continue
   t.phase='main'
   if i==0:t.own_turn()
   else:
    t.start(i);t.develop(i);t.check()
    if t.winner is None:t.combat(i)
    if t.postcombat and t.winner is None and i in t.live():
     t.phase='post';t.develop(i)
   t.check();t.finish()
   if t.winner is not None:break
  if t.winner is not None:break
 if t.winner is None:t.reason='technical_limit'
 status={None:'limit',-1:'draw',0:'win'}.get(t.winner,'loss')
 config=asdict(cfg)
 # Fingerprint code and configuration so incompatible runs cannot be pooled.
 code_hash=hashlib.sha256()
 for path in sorted(ROOT.glob('*.py')):
  code_hash.update(path.name.encode());code_hash.update(path.read_bytes())
 cohort_data=dict(bracket=bracket,config=config,code_sha256=code_hash.hexdigest(),schema=1,scenario=scenario,sampling=sampling)
 cohort=hashlib.sha256(json.dumps(cohort_data,sort_keys=True).encode()).hexdigest()
 pod=[p.archetype for p in t.players[1:]]
 return dict(t.summary(),version='Lab-0.4',bracket=bracket,seat=seat,outcome=status,mulligans=t.mulls,
             swap_log=dict(schema=1,cohort=cohort,conditions=cohort_data,deck_slots=list(cards),card_specs=cards,pod=pod),
             events=t.log,records=trace(cards,t.log),card_evaluation_ready=False)
def main():
 a=argparse.ArgumentParser()
 a.add_argument('bracket',choices=['B3','B4']);a.add_argument('--deck',type=Path,default=ROOT/'probe.json')
 a.add_argument('--pod',nargs=3);a.add_argument('--seed',type=int,default=710);a.add_argument('--games',type=int,default=4)
 a.add_argument('--out',required=True,type=Path)
 a.add_argument('--scenario',default='reference',help='Label for the documented test scenario')
 a.add_argument('--mix',choices=list(schedule.POOLS),default='balanced',help='B3 opponent schedule')
 args=a.parse_args()
 if not 1<=args.games<=300:a.error('1–300 games per case')
 cards=load(args.deck);counts=Counter()
 if args.bracket=='B4' and args.mix!='balanced':a.error('--mix applies to B3 only')
 if args.pod and not set(args.pod)<=set(b3.PROFILES if args.bracket=='B3' else b4.PLANS):a.error('Pod does not match bracket')
 fingerprint=hashlib.sha256(args.deck.read_bytes()).hexdigest()
 with args.out.open('x',encoding='utf8') as f:
  for j in range(args.games):
   seed=args.seed+j;pod=args.pod
   if pod is None and args.bracket=='B3':pod=schedule.pod_for_game(j,args.seed,args.mix)[1:]
   elif pod:
    perms=sorted(set(itertools.permutations(pod)))
    pod=perms[(j//4)%len(perms)]
   try:r=game(args.bracket,cards,seed,pod,j%4,scenario=args.scenario,
              sampling=("fixed:"+repr(sorted(args.pod)) if args.pod else args.mix if args.bracket=="B3" else "weighted"))
   except Exception as exc:
    r=dict(seed=seed,bracket=args.bracket,seat=j%4,profiles=pod,outcome='error',error=repr(exc))
   r['deck_sha256']=fingerprint;r['slots']=list(cards)
   f.write(json.dumps(r)+'\n');counts[r['outcome']]+=1
 print(dict(counts))
 if counts['error']:raise SystemExit(1)
if __name__=='__main__':main()
