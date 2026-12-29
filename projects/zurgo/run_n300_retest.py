import sys,json,collections, pathlib,signal
sys.path.insert(0,str(pathlib.Path.cwd()))
from projects.zurgo.full_adapter import full_game,submitted
def timeout_handler(*args): raise TimeoutError('game exceeded 8 seconds')
signal.signal(signal.SIGALRM,timeout_handler)
data,zones=submitted()
names=list(dict.fromkeys(zones['Commander']+zones['Maindeck']))
out={'configuration':{'games_per_bracket':300,'seeds':'13000–13299 paired','seat':'index modulo 4','limit':30,'purpose':'independent retest; pilot and opponents fixed'},'brackets':{}}
for bracket in ('B3','B4'):
 games=[]; cards={n:collections.Counter() for n in names}; stats=collections.Counter(); modes=collections.Counter()
 for i in range(300):
  signal.alarm(8)
  try:
   r=full_game(bracket,13000+i,seat=i%4)
  except TimeoutError:
   games.append({'seed':13000+i,'seat':i%4,'outcome':'timeout','round':None,'reason':'8s watchdog'})
   continue
  finally: signal.alarm(0)
  outcome=r['outcome']; win=outcome=='win'; events=r['events']; seen=set(); played=set(); early=set()
  if outcome not in ('win','loss','draw'):
   games.append({'seed':13000+i,'seat':i%4,'outcome':outcome,'round':r['round'],'reason':r['reason']})
   continue
  for e in events:
   if e['event']=='cast' and e.get('card','').rsplit('#',1)[0]=='Windcrag Siege':
    modes[e.get('mode') or 'Mardu']+=1
   if e['event'] not in ('access','cast','land'):continue
   n=e['card'].rsplit('#',1)[0]
   if n not in cards:continue
   if e['event']=='access':
    seen.add(n)
    if e.get('round',99)<=4:early.add(n)
   else:played.add(n)
  for n in names:
   c=cards[n]; c['drawn']+=int(n in seen); c['drawn_wins']+=int(n in seen and win)
   c['played']+=int(n in played); c['played_wins']+=int(n in played and win)
   c['t4_access']+=int(n in early); c['t4_wins']+=int(n in early and win)
  games.append({'seed':13000+i,'seat':i%4,'outcome':outcome,'round':r['round'],'reason':r['reason']})
  stats.update(r.get('stats',{}))
  if (i+1)%25==0: print(bracket,i+1,flush=True)
 out['brackets'][bracket]={'games':games,'cards':{n:dict(c) for n,c in cards.items()},'stats':dict(stats),'windcrag_cast_modes':dict(modes),'outcomes':dict(collections.Counter(g['outcome'] for g in games))}
 pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/zurgo-n300.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
