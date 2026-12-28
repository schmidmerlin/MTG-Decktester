from pod import *
import sys,os
pool=Path('pool.txt').read_text().splitlines()
assert len(set(pool))==len(pool)==107 and pool.pop()==cmd
assert sum(map(landopt,pool))==39 and sum(map(iscre,pool))==37
cheap.update(n for n in pool if iscre(n) and mv(n)<=2)
instants.update(n for n in pool if 'Instant' in typ(n))
class Game107(Pod):
 def __init__(g,s,d):
  assert len(d) in (98,99,108) and 30<=sum(map(landopt,d))<=45
  super().__init__(s,deck=d)
 def restore(g):
  if not g.has(EV):
   p=g.addperm(EV);p.update(cre=False,human=False)
 def combat(g):
  has=bool(g.permanents(EV) and g.permanents(EV)[0]['cre'])
  super().combat()
  if has and not g.has(EV):g.restore()
 def wipe(g,destroy):
  has=g.has(EV)
  super().wipe(destroy)
  if has and destroy and not g.has(EV):g.restore()
 def opponent(g,i,e,t):
  has=g.has(EV);exiled=len(g.rivals[i].targets)
  super().opponent(i,e,t)
  if has and not g.has(EV) and not any(p['n']==EV for p in g.phased) and EV not in g.rivals[i].targets[exiled:] and not g.stats['exileWipe']:g.restore()
def seed(base,j,f):return base+(j//4)*8+f*4+j%4
def game(s,d,label):
 g=Game107(s,d);r=g.play()
 assert g.end in ('win','loss_combo','loss_life','loss_draw','open','draw')
 if g.end=='win':assert not g.live()
 if g.end=='loss_combo':assert g.winner>=0
 return [s,'3.5' if g.soft else '4',label,g.end,r[5],g.winner if g.winner>=0 else '',g.mulls,g.commander_turn or '',sum(map(landopt,d)),'|'.join(n for n in pool if n not in d)]
def trials(args):
 s,labels=args
 return [game(s,d,k) for k,d in labels]
def screen():
 # Omit seven of eight cards in each block. Each card competes equally often.
 for epoch in range(12):
  rng=random.Random(492+epoch);arr=rng.sample(pool,106);order=rng.sample(range(106),106)
  for j,start in enumerate(order):
   vs=(arr*2)[start:start+8];core=[x for x in pool if x not in vs]
   idx=rng.randrange(99)
   group=[(x,core[:idx]+[x]+core[idx:]) for x in vs]
   for f in [0,1]:yield seed(40000000,106*epoch+j,f),group
def run(name,jobs):
 with multiprocessing.Pool(8) as mp,open(name+'.csv','w') as fo:
  w=csv.writer(fo);w.writerow('Seed Feld Variante Ausgang Runde Combosieger Mulligans Aragorn Landoptionen Cuts'.split())
  for batch in mp.imap(trials,jobs,chunksize=1):w.writerows(batch)
if __name__=='__main__':
 assert os.environ.get('PYTHONHASHSEED')=='0'
 run('Suche',screen())
