from series import *
from pathlib import Path
cuts=dict(h=[95,78,92],s=[50,1,77],i=[87,10,35],c=[20,53,9],l=[21,63,57],d=[93,46,41],r=[69,88,5],m=[3,29,83],e=[55,38,10],g=[61,41,90],j=[0,37,52],k=[8,42,46],t=[24,45,75])
pairs=[(n,main[i]) for l in Path('slots.txt').read_text().splitlines() for n in l.split('|')[1:] for i in cuts[l[0]]]
for n,c,m,co,ty,p,t in [('Sol Ring','{1}',1,[],'Artifact',0,0),('Champion of the Parish','{W}',1,['W'],'Creature — Human Soldier',1,1),('Coppercoat Vanguard','{1}{W}',2,['W'],'Creature — Human Soldier',2,2)]:
 cards[n]=dict(name=n,mana_cost=c,cmc=m,colors=co,type_line=ty,power=p,toughness=t,oracle_text='')
sol='Sol Ring';ch='Champion of the Parish';cop='Coppercoat Vanguard';ad='Adeline, Resplendent Cathar';jet='Jetmir, Nexus of Revels';blade='Dragonfire Blade';ber='Beregond of the Guard';voi='Voice of Victory';world='Worldly Tutor';pal='Raise the Palisade';stamp='Overwhelming Stampede';sur='Survival of the Fittest';cur='Cloudstone Curio';fg='Fierce Guardianship';den='Arcane Denial';alarm='Intruder Alarm';earth='Earthcraft';rh='Rhystic Study';tomb="Balin's Tomb";lands=['Sea of Clouds','Spectator Seating']
ACCEL.update([sol,earth]);DRAW.update(['Mentor of the Meek'])
class Test(Trial):
 def __init__(g,deck,slot,*args):
  g.deck=deck;g.slot=slot;g.seen=False;g.hit=set();g.stamp=False;g.blade=0;g.replays=0;g.search=False;g.pending=False
  super().__init__(*args)
 def hero(g,t,e):
  g.hit=set();g.stamp=False;g.search=False;g.replays=0
  super().hero(t,e);g.stamp=False
 def silenced(g):return any(g.has(x) for x in [voi,'Grand Abolisher','Kutzil, Malamet Exemplar'])
 def jet(g):return sum(len(g.creatures())>=x for x in (3,6,9)) if g.has(jet) else 0
 def alarm(g):
  if g.has(alarm):
   for p in g.creatures():p['tap']=False
   for us in g.units:
    for u in us:u[2]=False
 def attacking(g,a):
  if a and g.has(ad):
   for i in g.live():
    q=g.token();q['tap']=True;q['defender']=i;a.append(q)
  for p in a[:]:
   if p['n']==voi:
    for _ in range(2):
     q=g.token('warrior');q.update(temp=True,tap=True);a.append(q)
  if g.jet()==3:
   for p in a:p['double']=True
 def effective_power(g,p):
  return super().effective_power(p)+g.jet()+int(p['human'] and p['n']!=cop and g.has(cop))+2*(p['id']==g.blade)+(len(g.creatures()) if p['n']==ad else 0)
 def effective_toughness(g,p):return super().effective_toughness(p)+2*(p['id']==g.blade)
 def enter_cre(g,p):
  super().enter_cre(p);g.alarm()
  if p['human']:
   for q in g.permanents(ch):
    if q!=p:q['counters']+=1
   if g.has(ber):
    for q in g.creatures():q['buff']+=1;q['vigilance']=True;g.be[q['id']]+=1
  if g.has(cur) and g.replays<3 and not p['token'] and 'Artifact' not in typ(p['n']) and g.has(cmd):
   opts=[q for q in g.creatures() if q!=p and not q['token'] and mv(q['n'])<=2 and (q['tap'] or q['turn']==g.turn) and len(g.lib)>20]
   if opts and len(g.hand)<4:
    q=min(opts,key=lambda q:mv(q['n']));g.board.remove(q);g.hand.append(q['n']);g.replays+=1
 def priority(g,n):
  if n in [sol,'Springleaf Drum']:return 10
  if n in [sur,earth,world,'Mentor of the Meek']:return 8
  if n==blade:return 7 if g.has(cmd) else 2
  if n==jet:return 12 if len(g.creatures())>=2 else 4
  if n==stamp:return 12 if not g.combat_done and sum(g.ready(p) and not p['tap'] for p in g.creatures())>=3 else -10
  if n==pal:return 10 if not g.combat_done and len(g.humans())>=2 and sum(len(g.units[i]) for i in g.live())>=2 else -10
  return super().priority(n)
 def playland(g,n):
  if n==g.slot:g.seen=True
  super().playland(n)
  if n in lands+['Spire Garden'] and len(g.live())<2:g.board[-1]['tap']=True
 def cast(g,n,plan):
  if n==g.slot:g.seen=True
  super().cast(n,plan)
 def sources(g,n):
  a=super().sources(n)
  for p in g.permanents(sol):
   if not p['tap']:a.append((p,('CCC' if g.has('Kinnan, Bonder Prodigy') else 'CC',),''))
  return a
 def pay(g,plan):
  for i in plan[1]:
   p=plan[0][i][0]
   if p and p['n']==tomb:g.life-=2
  super().pay(plan)
 def cost_for(g,n,x=0):
  if n==fg and g.has(cmd):return int(g.has(th)),[],[]
  return super().cost_for(n,x)
 def enemycast(g):
  super().enemycast()
  if g.has(rh):g.draw(source=rh)
 def react(g,choices):
  if sw in choices:choices=choices+[fg,den,'Delay']
  a=super().react(choices)
  if a==g.slot:g.seen=True
  if a==den:g.pending=True
  return a
 def remove(g,i,t):
  if not g.units[i] or t<3+g.soft:return
  u=max(g.units[i],key=lambda u:u[0])
  if u[0]<4 and g.life>12:return
  a=g.react([ER,'Swords to Plowshares','Path to Exile','Chain of Vapor','Get Lost','Generous Gift','Resculpt'])
  if a:
   g.units[i].remove(u)
   if a=='Swords to Plowshares':g.hp[i]+=u[0]
   if a in ['Generous Gift','Resculpt']:g.units[i].append([3 if a=='Generous Gift' else 4,0,False,t])
   if a in (ER,'Path to Exile'):g.lands[i]=min(8,g.lands[i]+1)
   g.pool=[]
 def resolve(g,n):
  if n not in [world,pal,stamp]:return super().resolve(n)
  if g.counter and not g.muted and not g.silenced() and g.mana[getattr(g,"control",1)]>=2+g.has(th) and g.hp[getattr(g,"control",1)]>0:
   g.counter=False;g.used.add(2);g.mana[getattr(g,"control",1)]-=2+g.has(th);g.enemycast(getattr(g,"control",1))
   if not g.stop(getattr(g,"control",1)):return
  if n==world:
   g.tutor(n);g.lib.append(g.hand.pop())
  if n==pal:
   g.units=[[],[],[]]
   for p in g.creatures():
    if not p['human']:
     g.board.remove(p)
     if not p['token']:g.hand.append(p['n'])
  if n==stamp:
   x=max([g.effective_power(p) for p in g.creatures()]+[0]);g.stamp=True
   for p in g.creatures():p['buff']+=x;p['stampBonus']=x
 def extra_actions(g):
  if g.has(blade) and g.has(cmd) and not g.shroud(g.permanents(cmd)[0]):g.blade=g.permanents(cmd)[0]['id']
  if g.has(sur) and not g.search:
   opts=[n for n in g.hand if iscre(n) and n not in [kat,her]]
   plan=g.payment(world)
   if opts and plan and any(iscre(n) for n in g.lib):
    g.search=True;g.pay(plan);g.hand.remove(min(opts,key=g.priority));g.tutor(sur);return True
  # Earthcraft is handled by earthcraft_trial.EarthcraftTrial for the new F36 list.
  if False and g.has(earth):
   a=[p for p in g.creatures() if not p['tap'] and (not g.ready(p) or not g.sources(cmd))]
   b=[p for p in g.board if p['n'] in BASICS and p['tap']]
   if a and b and g.hand:a[0]['tap']=True;b[0]['tap']=False;return True
  return super().extra_actions()
def work(job):
 n,c,seeds=job;deck=main[:];deck[deck.index(c)]=n
 assert len(set(deck))==99
 result=[]
 for s in seeds:
  for f in range(2):
   for p in range(4):
    g=Test(deck,n,s,f,p,s%4);row=g.play()
    result.append([n,c,s,row[1],row[2],int(g.seen or any(q['n']==n for q in g.board)),g.end,g.storm,g.commander_turn or 0,row[5]])
 return result
if __name__=='__main__':
 N=int(sys.argv[1]);seeds={c:[] for n,c in pairs};i=0
 while min(map(len,seeds.values()))<N:
  deck=main[:];random.Random(i).shuffle(deck)
  for c in deck[-10:]:
   if c in seeds and len(seeds[c])<N:seeds[c].append(i)
  i+=1
 jobs=[(n,c,seeds[c][i:i+4]) for n,c in [(c,c) for c in seeds]+pairs for i in range(0,N,4)]
 with multiprocessing.Pool(8) as pool,open('data.csv','w') as out:
  w=csv.writer(out);w.writerow('slot cut seed field profile used result peak cmd turn'.split())
  for rows in pool.imap(work,jobs):w.writerows(rows)
