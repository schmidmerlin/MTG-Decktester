"""Deterministic heuristic goldfish. Supported effects are documented in README."""
import random,re,copy,collections,json,statistics
from common import *
V0=main[:]
LANDS={'Spire Garden':'RG',
 'Forest':'G','Island':'U','Mountain':'R','Plains':'W','Boseiju, Who Endures':'G',
 'Eiganjo, Seat of the Empire':'W','Otawara, Soaring City':'U','Dol Amroth':'U',
 'Henneth Annûn':'pool','Paths of the Dead':'human','Balin\'s Tomb':'CC',
 'Bountiful Promenade':'GW','Rejuvenating Springs':'GU','Sea of Clouds':'WU',
 'Spectator Seating':'RW','Breeding Pool':'GU','Hallowed Fountain':'WU','Sacred Foundry':'RW',
 'Steam Vents':'RU','Stomping Ground':'RG','Temple Garden':'GW','Jetmir\'s Garden':'RGW',
 'Spara\'s Headquarters':'GUW','Lush Portico':'GW','Hushwood Verge':'verge',
 'Command Tower':'WURG','City of Brass':'WURG','Mana Confluence':'WURG','Exotic Orchard':'WURG',
 'Plaza of Heroes':'plaza','Minas Tirith':'W','Three Tree City':'tree','Gaea\'s Cradle':'cradle'
}
FETCH={'Arid Mesa':('Mountain','Plains'),'Flooded Strand':('Plains','Island'),
 'Marsh Flats':('Plains','Swamp'),'Misty Rainforest':('Forest','Island'),
 'Scalding Tarn':('Island','Mountain'),'Windswept Heath':('Forest','Plains'),
 'Wooded Foothills':('Mountain','Forest')}
BASICS={'Forest','Island','Mountain','Plains'}
TAPPED={'Jetmir\'s Garden','Spara\'s Headquarters','Lush Portico'}
SHOCK={'Breeding Pool','Hallowed Fountain','Sacred Foundry','Steam Vents','Stomping Ground','Temple Garden'}
MDFC={'Sink into Stupor':'U','Witch Enchanter':'W'}
def land(n):return n in LANDS or n in FETCH
def landopt(n):return land(n) or n in MDFC
def iscre(n):return 'Creature' in typ(n)
def human(n):return 'Human' in typ(n) or 'Changeling' in oracle(n)
def spellcols(n):return ''.join(front(n).get('colors',[]))
def mv_cost(n):
 return re.findall(r'\{([^}]+)\}',cost(n))
def power(n):
 try:return int(front(n).get('power',0))
 except (ValueError,TypeError):return 0
def toughness(n):
 try:return int(front(n).get('toughness',0))
 except (ValueError,TypeError):return 0
DORK={'Avacyn\'s Pilgrim':'W','Birds of Paradise':'WURG','Noble Hierarch':'GWU',
 'Arcane Signet':'WURG','Fellwar Stone':'WURG','Chrome Mox':'imprint','Mox Diamond':'WURG',
 'Springleaf Drum':'drum','Katilda, Dawnhart Prime':'katilda','Inga and Esika':'inga',
 'Elven Chorus':'chorus','Bloom Tender':'bloom','Heronblade Elite':'heron',
 'Delighted Halfling':'halfling','Gaea\'s Cradle':'cradle'}
ACCEL=set(DORK)|{EV,'Three Visits','Farseek','Earthcraft','Nature\'s Lore','Skyshroud Claim','Green Sun\'s Zenith'}
DRAW={'Beast Whisperer','The One Ring','Rhystic Study','Glimpse of Nature','Skullclamp','Kindred Discovery','Mass Appeal','Elven Chorus','Temur Ascendancy','Inga and Esika','The Queen of Dale','Esper Sentinel','Archivist of Oghma','Kutzil, Malamet Exemplar'}
class Game:
 def __init__(self,deck,seed,trace=False):
  self.r=random.Random(seed);self.lib=deck[:];self.r.shuffle(self.lib)
  self.hand=[];self.board=[];self.grave=[];self.turn=0;self.pool=[];self.log=[];self.trace=trace
  self.hp=[40]*3;self.cd=[0]*3;self.cmdcasts=0;self.nonce=0;self.glimpse=False
  self.draws=0;self.casts=0;self.tokens=0;self.triggers=collections.Counter();self.metrics=[];self.engine_turn=None
  self.used_land=False;self.actions=0;self.ring=0;self.commander_turn=None;self.commander_opportunity=None;self.firstkill=None;self.win=None
  self.greaves_id=None;self.plotted={};self.profile=False;self.engine_draws=collections.Counter();self.engine_events=collections.Counter();self.cast_log=[];self.mana_spent=0;self.mana_generated=0;self.combos=set();self.monarch=False;self.current_x=0;self.combat_done=False;self.orb=False;self.scenario_log=[];self.mulls=0;self.initial=[];self.hold=[];self.top_used=0;self.untap_count=0;self.clamp_draw=0
  self.tutored=set();self.opening()
 def say(self,s):
  if self.trace:self.log.append(s)
 def draw(self,k=1,source=None):
  if source:
   self.engine_events[source]+=1;self.engine_draws[source]+=min(k,len(self.lib))
  for _ in range(k):
   if self.lib:self.drawns.add(self.lib[-1]);self.hand.append(self.lib.pop());self.draws+=1
 def keep_score(self,h):
  ls=[n for n in h if landopt(n)]
  if not ls:return -9
  if len(ls)>5:return -4
  colorset=set().union(*(self.staticcols(n) for n in ls))
  acc=sum(n in ACCEL and mv(n)<=2 for n in h)
  early=sum(not landopt(n) and mv(n)<=2 for n in h)
  draw=sum(n in DRAW for n in h)
  return (3 if 2<=len(ls)<=4 else 0)+min(len(colorset),4)*.55+min(acc,2)*.8+min(early,3)*.45+min(draw,1)*.8
 def opening(self):
  for attempt in range(4):
   h=[self.lib.pop() for _ in range(7)]
   if attempt==0:self.firsthand=h[:];self.firstnext=self.lib[-1]
   # London: first mulligan free; after the second bottom one, after third bottom two.
   bottom=max(0,attempt-1)
   if self.keep_score(h)>=5.3 or attempt==3:
    for _ in range(bottom):
     idx=min(range(len(h)),key=lambda i:self.bottom_score(h[i]))
     self.lib.insert(0,h.pop(idx))
    self.hand=h;self.initial=h[:];self.mulls=attempt;return
   self.lib+=h;self.r.shuffle(self.lib)
 def bottom_score(self,n):
  return (3 if landopt(n) else 0)+(2 if n in ACCEL and mv(n)<=2 else 0)+(2 if n in DRAW else 0)-max(0,mv(n)-3)*.7
 def staticcols(self,n):
  if n in MDFC:return set(MDFC[n])
  if n in FETCH:
   return set().union(*(set(LANDS.get(x,'')) for x in self.lib+self.hand if x in LANDS and any(t in typ(x).split(' — ')[-1].split() for t in FETCH[n])))
  x=LANDS.get(n,'')
  return set(x)&set('WURG') if x not in ('pool','human','verge','plaza','tree','cradle') else set({'pool':'','human':'WURG','verge':'G','plaza':'','tree':'','cradle':'G'}[x])
 def permanents(self,n=None):
  return [p for p in self.board if n is None or p['n']==n]
 def has(self,n):return any(p['n']==n for p in self.board)
 def count(self,n):return sum(p['n']==n for p in self.board)
 def creatures(self):return [p for p in self.board if p['cre']]
 def humans(self):return [p for p in self.board if p['cre'] and p['human']]
 def haste(self):return self.has(CR) or self.has('Samut, Hazoret\'s Champion') or self.has('Temur Ascendancy') or self.has('Rising of the Day')
 def ready(self,p):
  return p['turn']<self.turn or self.haste() or p['id']==self.greaves_id or p['token']=='knight'
 def shroud(self,p):return p['id']==self.greaves_id and self.has('Lightning Greaves')
 def addperm(self,n,token=None,tapped=False):
  self.nonce+=1
  p={'id':self.nonce,'n':n,'cre':bool(token) or iscre(n),'human':token=='human' if token else human(n) or n in ('Roaming Throne','Realmwalker'),
    'p':1 if token else power(n) if iscre(n) else 0,'t':1 if token else toughness(n) if iscre(n) else 0,
    'turn':self.turn,'tap':tapped,'token':token,'counters':0,'buff':0,'equip':None,'land':False}
  if not token:p['land']=land(n) or n in MDFC and n in self.played_mdfc if hasattr(self,'played_mdfc') else land(n)
  self.board.append(p)
  return p
 def token(self,kind='human'):
  self.tokens+=1
  p=self.addperm('@'+kind,token=kind) if False else None
  self.nonce+=1
  p={'id':self.nonce,'n':'@'+kind,'cre':True,'human':kind in ('human','knight','twotone'),'p':4 if kind=='golem' else 2 if kind in ('knight','zombie') else 1,'t':4 if kind=='golem' else 2 if kind in ('knight','zombie') else 1,'turn':self.turn,
     'tap':False,'token':kind,'counters':0,'buff':0,'equip':None,'land':False}
  self.board.append(p);self.enter_cre(p);return p
 def enter_cre(self,p):
  n=p['n']
  if self.orb:return
  if self.has('Champion of Lambholt'):
   for q in self.permanents('Champion of Lambholt'):
    if q is not p:q['counters']+=1
  if p['human']:
   if n=="Thalia's Lieutenant":
    for q in self.humans():
     if q is not p:q['counters']+=1
   for q in self.permanents("Thalia's Lieutenant"):
    if q is not p:q['counters']+=1
  if self.has('Intruder Alarm'):
   self.alarm()
   self.untap_count+=1;self.engine_events['Intruder Alarm']+=1
  if p['human']:
   for q in self.permanents('Kyler, Sigardian Emissary'):
    if q is not p:q['counters']+=1+int(self.has('Annie Joins Up'))+int(self.has('Roaming Throne'))
   for q in self.permanents('Heronblade Elite'):
    if q is not p:q['counters']+=1+int(self.has('Roaming Throne'))
  if self.has('Kindred Discovery') and p['human']:self.draw(source='Kindred Discovery')
  if self.has('Mentor of the Meek') and len(self.lib)>self.buffer()+8 and n!='Mentor of the Meek' and self.effective_power(p)<=2:
   plan=self.generic_payment(1)
   if plan:self.pay(plan);self.draw(source='Mentor of the Meek')
  if (not self.guard or len(self.lib)>len(self.humans())+self.buffer()+8) and self.has('Temur Ascendancy') and self.effective_power(p)>=4:self.draw(source='Temur Ascendancy')
  if n=='Resolute Reinforcements':self.token('soldier')
  if n=='Aragorn, King of Gondor':self.monarch=True
  if not p['token'] and 'Legendary' in typ(n) and self.has('Kellan Joins Up'):
   for q in self.creatures():q['counters']+=1
  if n=='Horn of Gondor':self.token()
  if n=='Kellan Joins Up':pass
 def land_options(self,p,forcard=None):
  n=p['n']
  if n in MDFC:return [MDFC[n]],''
  s=LANDS.get(n,'')
  if s=='pool':
   cols=set()
   for q in self.board:
    if q is p or not q['land'] or q['n']=='Henneth Annûn':continue
    cols|=self.staticcols(q['n']) if q['n'] not in FETCH else set()
   return list(cols) or [],''
  if s=='verge':return list('GW' if any(q['land'] and q['n'] not in FETCH and q['n'] not in MDFC and any(t in typ(q['n']) for t in ('Forest','Plains')) for q in self.board) else 'G'),''
  if s=='human':return ['C']+list('WURG'),'human'
  if s=='plaza':
   cols=set()
   for q in self.board:
    if not q['token'] and not q['land'] and 'Legendary' in typ(q['n']):cols.update(spellcols(q['n']))
   return ['C']+list(set('WURG') if 'Legendary' in typ(forcard) else cols),''
  if s=='tree':
   k=len(self.humans())
   return ['C']+([c*k for c in 'WURG'] if k>=3 else []),'tree'
  if s=='cradle':return ['G'*len(self.creatures())] if self.creatures() else [],''
  return list(s) if s!='CC' else ['CC'],''
 def sources(self,casting):
  result=[]
  cre=self.creatures();has_ward=self.has('Katilda, Dawnhart Prime')
  allmana=self.has('Elven Chorus') or self.has(EV);inga=self.has('Inga and Esika')
  for p in self.board:
   n=p['n']
   if p['tap']:continue
   opts=[];restrict=''
   if p['land']:opts,restrict=self.land_options(p,casting)
   elif n in {'Arcane Signet','Fellwar Stone','Chrome Mox','Mox Diamond','Springleaf Drum'} and not p['cre']:
    if n=='Gaea\'s Cradle':continue
    val=DORK[n]
    if val=='drum':
     if any(not q['tap'] for q in cre):opts=list('WURG');restrict='drum'
    elif val=='imprint':opts=list(p.get('imprint',''))
    else:opts=list(val)
   elif p['cre'] and (self.ready(p) or self.has(SH) or 'Haste' in (oracle(n) if not p['token'] else '')):
    if n in DORK and n not in ('Katilda, Dawnhart Prime','Inga and Esika','Elven Chorus'):
     val=DORK[n]
     if val=='bloom':
      cs=set()
      for q in self.board:
       if not q['land'] and not q['token']:cs.update(spellcols(q['n']))
       elif q['token'] in ('human','soldier'):cs.add('W')
       elif q['token']=='twotone':cs.update('GW')
       elif q['token'] in ('knight','warrior'):cs.add('R')
      opts=[''.join(sorted(cs))] if cs else []
     elif val=='heron':opts=[c*self.effective_power(p) for c in 'WURG']
     elif val=='halfling':opts=['C']+list('WURG');restrict='legendspell' # C unrestricted handled separately below
     else:opts=list(val) if len(val)<=4 else [val]
    if has_ward and p['human']:
     pc=('GW' if p['token']=='twotone' else 'R' if p['token'] in ('knight','warrior') else 'W') if p['token'] else spellcols(n)
     opts+=list(pc)
    if allmana:opts+=list('WURG');restrict=''
    elif inga and iscre(casting):opts+=list('WURG')
   if not opts:continue
   if restrict=='human' and not (iscre(casting) and human(casting)):opts=['C']
   if restrict=='legend' and ('Legendary' not in typ(casting)):opts=['C']
   elif restrict=='legendspell' and 'Legendary' not in typ(casting):opts=['C']
   elif restrict=='creature' and not iscre(casting):opts=[]
   if restrict=='tree':opts=[x for x in opts if len(x)==1] # activated colour burst omitted
   if opts and self.has('Kinnan, Bonder Prodigy') and not p['land']:
    opts=[o+c for o in opts for c in dict.fromkeys(o)]
   if opts:result.append((p,tuple(dict.fromkeys(opts)),restrict))
  return result
 def cost_for(self,n,x=0):
  syms=mv_cost(n)
  generic=sum(int(x) for x in syms if x.isdigit())+syms.count('X')*x
  cols=[x for x in syms if x in ('W','U','R','G','C')]
  hybrid=[x for x in syms if '/' in x]
  if n in self.plotted and self.plotted[n]<self.turn:
   generic=0;cols=[];hybrid=[]
  if self.has('Aluren') and iscre(n) and mv(n)<=3:
   generic=0;cols=[];hybrid=[]
  if self.has('Thalia, Guardian of Thraben') and not iscre(n):generic+=1
  if self.has('Herald\'s Horn') and iscre(n) and human(n):generic=max(0,generic-1)
  if n==cmd:generic+=2*self.cmdcasts
  return generic,cols,hybrid
 def payment(self,n,x=0):
  generic,cols,hybrid=self.cost_for(n,x)
  src=self.sources(n)
  # Represent pool as a free source with fixed output.
  if self.pool:src=[(None,(''.join(self.pool),),'pool')]+src
  src.sort(key=lambda z:(z[0] is None, not(z[0] and z[0]['land']),len(z[1]))) if False else None
  order=self.rank_sources(src,n) if getattr(self,'late',0) and (self.turn>=4 or getattr(self,'tariff',0)) else None
  # Spend existing mana first. Prefer narrow sources for coloured requirements.
  need=cols+hybrid
  if generic+len(need)>sum(max(map(len,o)) for _,o,_ in src):return None
  def matches(sym,out):
   return [c for c in out if c in sym.split('/')] if '/' in sym else ([sym] if sym in out else [])
  choices=[]
  for sym in need:
   choices.append((sym,[(i,c) for i,(_,opts,_) in enumerate(src) for opt in opts for c in matches(sym,opt)]))
  choices.sort(key=lambda q:len(q[1]))
  if any(not v for _,v in choices):return None
  def solve(j,used,pool,spent):
   if j==len(choices):
    if len(pool)>=generic:return used,pool,spent
    # choose minimal activations, prefer less flexible sources
    candidates=sorted((i for i in range(len(src)) if i not in used),key=lambda i:order[i] if order else (0 if src[i][0] is None else 1 if src[i][0]['land'] != getattr(self,'prefer',False) else 2,len(src[i][1])))
    u=used.copy();pl=pool[:];sp=spent[:]
    for i in candidates:
     opt=max(src[i][1],key=len)
     u[i]=opt;pl+=list(opt)
     if len(pl)>=generic:break
    return (u,pl,sp) if len(pl)>=generic else None
   sym,cs=choices[j]
   for i,c in sorted(set(cs),key=lambda z:order[z[0]] if order else (0 if src[z[0]][0] is None else 1 if src[z[0]][0]['land'] != getattr(self,'prefer',False) else 2,len(src[z[0]][1]))):
    # existing pool and multi-mana sources may pay further symbols
    if i in used:continue
    opts=[o for o in src[i][1] if c in o]
    for o in opts:
     rem=list(o);rem.remove(c)
     ans=solve(j+1,{**used,i:o},pool+rem,spent+[c])
     if ans:return ans
   for k,c in enumerate(pool):
    if c in sym.split('/'):
     ans=solve(j+1,used,pool[:k]+pool[k+1:],spent+[c])
     if ans:return ans
   return None
  ans=solve(0,{},[],[])
  if not ans:return None
  used,rem,spent=ans
  # Consume generic from residual pool.
  if self.pool and 0 not in used: rem=list(self.pool)+rem[generic:];generic=0
  return src,used,rem[generic:],spent
 def pay(self,plan):
  src,used,remain,_=plan
  generated=sum(len(out) for i,out in used.items() if src[i][0] is not None)
  self.mana_generated+=generated;self.mana_spent+=len(self.pool)+generated-len(remain);self.pool=remain[:]
  for i,out in used.items():
   p,_,r=src[i]
   if p is None:continue
   p['tap']=True
   if r=='drum':
    q=next((q for q in self.creatures() if not q['tap'] and q['id'] not in {src[j][0]['id'] for j in used if src[j][0]}),None)
    if q:q['tap']=True
 def fetch(self,n):
  targets=[x for x in self.lib if x in LANDS and x not in FETCH and any(t in typ(x).split(' — ')[-1].split() for t in FETCH[n])]
  if not targets:return
  def score(x):
   cols=self.staticcols(x);existing=set().union(*(self.staticcols(p['n']) for p in self.board if p['land'])) if any(p['land'] for p in self.board) else set()
   need=set('WURG')-existing
   wanted=set(c for a in self.hand if not landopt(a) and mv(a)<=self.turn+1 for c in spellcols(a))
   return len(cols&need)*3+len(cols&need&wanted)*2+len(cols&set('WG'))-int(x in TAPPED)*4
  target=max(sorted(targets),key=score);self.lib.remove(target);self.r.shuffle(self.lib)
  self.playland(target)
 def playland(self,n):
  if n in FETCH:self.fetch(n);return
  tapped=n in TAPPED or n=='Minas Tirith' and not any(not p['token'] and not p['land'] and 'Legendary' in typ(p['n']) for p in self.board)
  if n in MDFC:self.played_mdfc={n}
  p=self.addperm(n,tapped=tapped);p['land']=True;p['cre']=False;p['human']=False
 def choose_land(self):
  opts=[n for n in self.hand if landopt(n)]
  if not opts:return False
  existing=set().union(*(self.staticcols(p['n']) for p in self.board if p['land'])) if any(p['land'] for p in self.board) else set()
  def score(n):
   c=self.staticcols(n)
   return 3*len(c-existing)+len(c)*.35-(4 if n in TAPPED or n=='Minas Tirith' and self.turn==1 else 0)-(1.2 if n in MDFC and not any(land(x) for x in self.hand) else 0)+(1 if n in FETCH else 0)
  n=max(opts,key=score);self.hand.remove(n);self.drops.add(n);self.playland(n);self.used_land=True;self.say('land '+n);return True
 def cast_triggers(self,n):
  cs=spellcols(n);a=self.has(cmd)
  mult=1+int(self.has('Annie Joins Up'))+int(self.has('Roaming Throne'))
  if a:
   for c in cs:
    self.triggers[c]+=mult
    for _ in range(mult):
     if c=='W':self.token()
     if c=='R':self.damage(3,False)
     if c=='G':
      targets=[q for q in self.creatures() if not self.shroud(q)]
      if targets:
       targets=self.ktarget(targets);ar=max(targets,key=lambda q: (self.ready(q) and not q['tap'],q['n']=='Heronblade Elite' and len(self.hand)>=2,q['n']==cmd,q['p']+q['counters']))
       ar['buff']+=4;self.gr[ar['id']]+=4
   if 'U' in cs and self.lib:
    top=self.lib[-2:];del self.lib[-2:]
    for x in top:
     if land(x) and sum(p['land'] for p in self.board)>=5:self.lib.insert(0,x)
     else:self.lib.append(x)
  if self.glimpse and iscre(n):self.draw(source='Glimpse of Nature')
  if self.has('Beast Whisperer') and iscre(n):self.draw(source='Beast Whisperer')
  if self.has('Inga and Esika') and iscre(n) and getattr(self,'creature_mana_spent',0)>=3:self.draw(1+int(self.has('Annie Joins Up'))+int(self.has('Roaming Throne')),source='Inga and Esika')
  if self.has('Chulane, Teller of Tales') and iscre(n):
   for _ in range(1+int(self.has('Annie Joins Up'))+int(self.has('Roaming Throne'))):
    self.draw(source='Chulane, Teller of Tales')
    lands=[x for x in self.hand if land(x)]
    if lands:
     x=max(lands,key=lambda a:len(self.staticcols(a)));self.hand.remove(x);self.playland(x);self.board[-1]['ramp']='Chulane, Teller of Tales'
  if self.has('Torens, Fist of the Angels') and iscre(n):
   for _ in range(1+int(self.has('Annie Joins Up'))+int(self.has('Roaming Throne'))):self.token('twotone')
 def damage(self,amount,commander):
  alive=[i for i in range(3) if self.hp[i]>0 and self.cd[i]<21]
  if not alive:return
  i=alive[0]
  if commander:self.cd[i]+=amount
  self.hp[i]-=amount
  if self.hp[i]<=0 or self.cd[i]>=21:
   if self.firstkill is None:self.firstkill=self.turn
   self.say('opponent eliminated '+str(i+1))
 def priority(self,n):
  if n in ("Nature's Lore",'Skyshroud Claim','Farseek','Three Visits'):return 9 if self.turn<=5 else 4
  if n==CR:return 9 if self.creatures() or len(self.hand)>2 else -1
  if n in (SH,EV):return 10
  if n=='Manamorphose':return 7
  if n=='Lightning Greaves':return 7 if self.creatures() else -5
  if n=='Kinnan, Bonder Prodigy':return 10
  if n in ('Mox Diamond','Chrome Mox'):return 11
  if n in ('Chulane, Teller of Tales','Aluren'):return 9
  if n==cmd:return 6 if not self.has(cmd) else -100
  if n in {'Avacyn\'s Pilgrim','Birds of Paradise','Noble Hierarch','Delighted Halfling','Bloom Tender','Katilda, Dawnhart Prime','Heronblade Elite','Inga and Esika','Elven Chorus','Arcane Signet','Fellwar Stone','Earthcraft','Gaea\'s Cradle'}:return 10 if self.turn<=3 else 5
  if n in {'Beast Whisperer','The One Ring','Rhystic Study','Kindred Discovery','Skullclamp','Torens, Fist of the Angels','Temur Ascendancy','Intruder Alarm','Cloudstone Curio','Survival of the Fittest'}:return 9
  if n=='Mass Appeal':return 8 if len(self.humans())>=2 else -5
  if n=="Akroma's Will":return 8 if not self.combat_done and len([p for p in self.creatures() if p['turn']<self.turn or self.haste()])>=3 else -5
  if n=='Boros Charm':return 7 if not self.combat_done and self.has(cmd) and self.ready(self.permanents(cmd)[0]) and not self.shroud(self.permanents(cmd)[0]) else -5
  if n=='Glimpse of Nature':return 11 if self.turn>=3 and sum(iscre(x) and x!=cmd for x in self.hand)>=2 else -5
  if n in {'Green Sun\'s Zenith','Finale of Devastation','Eladamri\'s Call','Imperial Recruiter','Recruiter of the Guard','Ranger-Captain of Eos'}:return 7
  if iscre(n):return 3+min(power(n),4)*.35+(1 if human(n) else 0)
  if n in {'Forth Eorlingas!','Horn of Gondor','Herald\'s Horn','Annie Joins Up','Rising of the Day','Roaming Throne','Kellan Joins Up','Aura Shards'}:return 4
  return -10
 def xtarget(self,n):
  if n in ('Finale of Devastation','Forth Eorlingas!'):
   for x in range(14,1,-1):
    if self.payment(n,x):return x
   return 2
  return 1 if n=="Green Sun's Zenith" else 0
 def tutor(self,n):
  eligible=[x for x in self.lib if iscre(x)]
  if n=='Imperial Recruiter':eligible=[x for x in eligible if power(x)<=2]
  if n=='Recruiter of the Guard':eligible=[x for x in eligible if toughness(x)<=2]
  if n=='Ranger-Captain of Eos':eligible=[x for x in eligible if mv(x)<=1]
  if n=="Green Sun's Zenith":eligible=[x for x in eligible if 'G' in spellcols(x) and mv(x)<=self.current_x]
  if n=='Finale of Devastation':eligible=[x for x in eligible if mv(x)<=self.current_x]
  if not eligible:return
  order=['Beast Whisperer','Katilda, Dawnhart Prime','Heronblade Elite','Inga and Esika','Esper Sentinel','Birds of Paradise','Noble Hierarch','Avacyn\'s Pilgrim','Torens, Fist of the Angels','Grand Abolisher']
  if len(self.humans())>=4:order=['Kyler, Sigardian Emissary',"Greymond, Avacyn's Stalwart","Samut, Hazoret's Champion"]+order
  if len(self.hand)<3 and any(self.has(k) for k in ('Katilda, Dawnhart Prime','Elven Chorus','Inga and Esika')) and len(self.humans())<4:order=['The Queen of Dale','Esper Sentinel','Éowyn, Shieldmaiden']+order
  if self.turn<=3 and n=='Ranger-Captain of Eos' and len(self.creatures())<=2:order=['Birds of Paradise','Noble Hierarch','Delighted Halfling']+order
  if any(self.rocks) and self.turn>=4 and not self.has('Aura Shards') and len(self.humans())<3:order=['Loran of the Third Path']+order
  if n=='Ranger-Captain of Eos' and getattr(self,'mode','')=='bird':order=['Birds of Paradise','Noble Hierarch','Delighted Halfling']+order
  if not any(self.has(z) for z in (EV,'Katilda, Dawnhart Prime','Inga and Esika')) and len(self.creatures())>=2:order=['Katilda, Dawnhart Prime',EV,'Inga and Esika']+order
  if len(self.creatures())>=6:order=['Jetmir, Nexus of Revels']+order
  target=min(eligible,key=lambda x:(order.index(x) if x in order and not self.has(x) else 100, mv(x),x))
  self.tutored.add(target);self.lib.remove(target);self.r.shuffle(self.lib)
  if n in ("Green Sun's Zenith",'Finale of Devastation'):
   if not self.has('Containment Priest'):
    if hasattr(self,'origin'):self.origin(target,'direct')
    p=self.addperm(target);self.enter_cre(p)
  else:self.access(target,"tutor");self.hand.append(target);self.logx['tutor'][n]+=1
 def resolve(self,n):
  if n in {'Eladamri\'s Call',"Green Sun's Zenith",'Finale of Devastation'}:
   self.tutor(n)
   if n=='Finale of Devastation' and self.current_x>=10:
    for p in self.creatures():p['buff']+=self.current_x;p["haste"]=True;self.fx[p["id"]]=self.current_x
  elif n=='Manamorphose':
   avail=collections.Counter(c for _,opts,_ in self.sources(cmd) for opt in opts for c in opt if c in 'WURG')
   for _ in range(2):
    c=min('WURG',key=lambda c:avail[c]);self.pool.append(c);avail[c]+=1
   self.draw(source='Manamorphose')
  elif n=='Mass Appeal':self.draw(len(self.humans()),source='Mass Appeal')
  elif n=='Glimpse of Nature':self.glimpse=True
  elif n=='Forth Eorlingas!':
   self.forth_cast=True
   for _ in range(self.current_x):self.token('knight')
  elif n=="Akroma's Will":
   for p in self.creatures():p['double']=True;p['vigilance']=True
  elif n=='Boros Charm':
   if self.has(cmd) and not self.shroud(self.permanents(cmd)[0]):self.permanents(cmd)[0]['double']=True;self.charm=True
  elif n in ('Nature\'s Lore','Skyshroud Claim','Farseek','Three Visits'):
   for _ in range(2 if n=='Skyshroud Claim' else 1):
    eligible=[x for x in self.lib if land(x) and any(t in typ(x) for t in (('Plains','Island','Mountain','Swamp') if n=='Farseek' else ('Forest',)))]
    if eligible:
     x=max(sorted(eligible),key=lambda a:(a not in TAPPED,len(self.staticcols(a)-set().union(*(self.staticcols(p["n"]) for p in self.board if p["land"]))),len(self.staticcols(a))))
     self.lib.remove(x);self.playland(x);self.board[-1]['ramp']=n;self.r.shuffle(self.lib)
     if n=='Farseek':self.board[-1]['tap']=True;self.life+=2*(x in SHOCK)
  elif n=='Finale of Devastation' and self.current_x>=10:pass
  elif n in ('Flawless Maneuver','Galadriel\'s Dismissal'):pass
  elif n in ('Chrome Mox','Mox Diamond'):
   p=self.addperm(n)
   eligible=[x for x in self.hand if (land(x) if n=='Mox Diamond' else not landopt(x) and 'Artifact' not in typ(x) and spellcols(x))]
   if eligible:
    x=min(eligible,key=self.bottom_score);self.hand.remove(x);self.grave.append(x) if n=='Mox Diamond' else None
    p['imprint']=spellcols(x)
   elif n=='Mox Diamond':self.board.remove(p);self.grave.append(n)
  elif n=='Skullclamp':self.addperm(n)
  elif iscre(n):
   p=self.addperm(n);self.enter_cre(p)
   if not self.orb and n in ('Imperial Recruiter','Recruiter of the Guard','Ranger-Captain of Eos'):
    for _ in range(1+int(self.has('Roaming Throne'))):self.tutor(n)
  elif 'Artifact' in typ(n) or 'Enchantment' in typ(n):
   self.addperm(n)
   if n=='Kellan Joins Up':
    targets=[x for x in self.hand if not land(x) and mv(x)<=3]
    if targets:
     x=max(targets,key=lambda x:self.priority(x));self.hand.remove(x);self.plotted[x]=self.turn
   if n=='Horn of Gondor':self.token()
  elif hasattr(self,'special_resolve') and self.special_resolve(n):pass
  else:self.grave.append(n)
 def cast(self,n,plan):
  src,used,remain,_=plan
  self.creature_mana_spent=max(0,sum(len(out) for i,out in used.items() if src[i][0] is not None and src[i][0]['cre'])-len(remain))
  self.pay(plan)
  self.current_x=self.xtarget(n) if False else getattr(self,'planned_x',{}).get(n,0)
  if n==cmd:self.cmdcasts+=1
  elif n in self.hand:self.hand.remove(n)
  elif n in self.plotted and self.plotted[n]<self.turn:del self.plotted[n]
  elif self.lib and self.lib[-1]==n:self.lib.pop();self.top_used+=1
  else:raise ValueError(n)
  self.casts+=1;self.actions+=1;self.cast_log.append([self.turn,n]);self.say('cast '+n)
  self.cast_triggers(n)
  self.resolve(n)
  if n==cmd and self.commander_turn is None:self.commander_turn=self.turn
 def effective_power(self,p):
  t=p['p']+p['counters']+p['buff']
  if p['human'] and self.has("Greymond, Avacyn's Stalwart") and len(self.humans())>=4:t+=2
  if p['human'] and p['n']!='Kyler, Sigardian Emissary':
   t+=sum(q['counters'] for q in self.permanents('Kyler, Sigardian Emissary'))
  return t
 def effective_toughness(self,p):
  t=p['t']+p['counters']+p['buff']
  if p['human'] and self.has("Greymond, Avacyn's Stalwart") and len(self.humans())>=4:t+=2
  if p['human'] and p['n']!='Kyler, Sigardian Emissary':
   t+=sum(q['counters'] for q in self.permanents('Kyler, Sigardian Emissary'))
  return t
 def extra_actions(self):
  if False and self.has('Lightning Greaves'):
   rank=lambda p:3 if p['n']==cmd else 2 if p['n'] in DORK else 0
   current=next((p for p in self.creatures() if p['id']==self.greaves_id),None)
   floor=rank(current) if current and current['turn']==self.turn else 0
   fresh=[p for p in self.creatures() if not self.ready(p) and rank(p)>floor]
   if fresh:
    target=max(fresh,key=rank);self.greaves_id=target['id'];return True
  if self.has('Horn of Gondor') and (not self.has('Kindred Discovery') or len(self.lib)>self.buffer()+2*len(self.humans())+6) and (self.combat_done or len(self.humans())>=4):
   p=self.permanents('Horn of Gondor')[0]
   plan=self.generic_payment(3)
   if not p['tap'] and plan:
    self.pay(plan);p['tap']=True;k=len(self.humans())
    for _ in range(k):self.token()
    self.say('Horn creates '+str(k));return True
  if False:
   basics=[p for p in self.board if p['land'] and p['n'] in BASICS and p['tap']]
   untapped=[p for p in self.creatures() if not p['tap']]
   if basics and untapped:
    q=min(untapped,key=lambda p:(p['turn']<self.turn,p['n'] in DORK))
    q['tap']=True;basics[0]['tap']=False;self.engine_events['Earthcraft']+=1;return True
  if self.has('The One Ring'):
   p=self.permanents('The One Ring')[0]
   if not p['tap'] and len(self.lib)>self.buffer()+self.ring+2 and self.life>self.ring+2:
    p['tap']=True;self.ring+=1;self.draw(self.ring,source='The One Ring');self.say('Ring draws '+str(self.ring));return True
  if (self.turn>4 or not getattr(self,'guard4',False)) and self.has('Skullclamp') and len(self.lib)>self.buffer()+12:
   targets=[p for p in self.creatures() if p['token'] and self.effective_toughness(p)<=1 and not p['equip'] and not self.shroud(p)]
   plan=self.payment('Skullclamp') if False else self.generic_payment(1)
   if targets and plan:
    self.pay(plan);p=targets[0];self.board.remove(p)
    if not p['token']:self.grave.append(p['n'])
    self.draw(2,source='Skullclamp');self.clamp_draw+=2;self.say('Clamp draws 2');return True
  return False
 def generic_payment(self,k,exclude=None):
  src=[z for z in self.sources('Arcane Signet') if z[0] is not exclude and z[2] not in ('human','legend','legendspell','creature','drum')]
  if self.pool:src=[(None,(''.join(self.pool),),'pool')]+src
  used={};remaining=[]
  for i,(p,opts,_) in sorted(enumerate(src),key=lambda z:(0 if z[1][0] is None else 1 if z[1][0]['land'] else 2)):
   if len(remaining)>=k:break
   out=max(opts,key=len);used[i]=out;remaining+=list(out)
  return (src,used,remaining[k:],[]) if len(remaining)>=k else None
 def mainphase(self):
  for _ in range(30):
   if self.endcheck() or (self.guard and self.has("Kindred Discovery") and len(self.lib)<=self.buffer()+len(self.humans())+5):break
   if hasattr(self,'cmdprobe') and not self.cmdcasts:self.cmdprobe()
   if self.commander_opportunity is None and not self.has(cmd) and self.payment(cmd):
    self.commander_opportunity=self.turn
   if self.extra_actions():continue
   available=[n for n in self.hand if not land(n) and n!='Sink into Stupor']
   if not self.combat_done:available += [n for n,t in self.plotted.items() if t<self.turn]
   if not self.has(cmd):available.append(cmd)
   if self.lib and iscre(self.lib[-1]) and (self.has('Elven Chorus') or self.has('Realmwalker') and human(self.lib[-1]) or self.has('Sigarda, Font of Blessings') and (human(self.lib[-1]) or 'Angel' in typ(self.lib[-1]))):available.append(self.lib[-1])
   options=sorted(available,key=lambda n:(self.priority(n),-mv(n)),reverse=True)
   chosen=None
   for n in options:
    if self.priority(n)<0:continue
    if n not in self.hand and n!=cmd and n not in self.plotted and not (self.lib and n==self.lib[-1] and (self.has('Elven Chorus') or self.has('Realmwalker') and human(n) or self.has('Sigarda, Font of Blessings') and (human(n) or 'Angel' in typ(n)))):continue
    x=self.xtarget(n);plan=self.payment(n,x)
    if plan and n=='Mox Diamond' and not any(land(x) for x in self.hand):continue
    if plan and n=='Chrome Mox' and not any(x!=n and not landopt(x) and 'Artifact' not in typ(x) and spellcols(x) for x in self.hand):continue
    if plan and self.skip(n,plan,x):continue
    if plan:chosen=(n,plan);self.planned_x={n:x};break
   if not chosen:break
   if hasattr(self,'diag') and not self.cmdcasts and chosen[0]!=cmd and self.payment(cmd):self.diag.setdefault('firstOverCmd',chosen[0])
   self.dispatch(chosen,options)
   if self.actions>100:break
 def combat(self):
  attackers=[p for p in self.creatures() if not p['tap'] and (self.ready(p) or p.get('haste'))]
  # Do not tap mana creatures through attacks while Intruder Alarm is in play.
  if self.has('Intruder Alarm'):attackers=[p for p in attackers if p['n'] not in DORK]
  animosity=sum(p['human'] for p in attackers)-1 if self.has('Shared Animosity') else 0
  for p in attackers[:]:
   if p['n']=='Voice of Victory':
    for _ in range(2):
     q=self.token('warrior');q['temp']=True;q['tap']=True;attackers.append(q)
  if attackers and self.has('Adeline, Resplendent Cathar'):
   for enemy in self.foes:
    if enemy.hp>0:
     q=self.token();q['tap']=True;q['assigned']=enemy.s;attackers.append(q)
  jet=sum(len(self.creatures())>=x for x in (3,6,9)) if self.has('Jetmir, Nexus of Revels') else 0
  if self.has('Kindred Discovery'):self.draw(sum(p['human'] for p in attackers),source='Kindred Discovery')
  attackers.sort(key=lambda p:(p['n']==cmd,p['p']+p['counters']+p['buff']),reverse=True)
  for p in attackers:
   if not (jet or 'Vigilance' in (oracle(p['n']) if not p['token'] else '') or self.has('Inga and Esika') or p.get('vigilance')):p['tap']=True
   dmg=p['p']+p['counters']+p['buff']
   if p['human'] and self.has('Greymond, Avacyn\'s Stalwart') and len(self.humans())>=4:dmg+=2
   dmg+=sum(q['counters'] for q in self.permanents('Kyler, Sigardian Emissary')) if p['human'] and p['n']!='Kyler, Sigardian Emissary' else 0
   if p['n']==cmd and self.has('Aragorn, King of Gondor'):pass
   if p['n']=='Adeline, Resplendent Cathar':dmg+=len(self.creatures())
   dmg+=jet
   if jet==3:p['double']=True
   if p['human'] and p.get('assigned') is None:dmg+=animosity
   if p.get('double'):dmg*=2
   if dmg>0:self.strike(p,dmg)
  for p in attackers:p.pop('assigned',None)
  if attackers and getattr(self,'forth_cast',False):self.monarch=True
  if attackers and self.has('Kutzil, Malamet Exemplar') and any(self.effective_power(p)>p['p'] for p in attackers):self.draw(source='Kutzil, Malamet Exemplar')
 def table_events(self):
  # Scripted opponent spells, after our turn. This is a sensitivity scenario.
  if self.has('Rhystic Study'):
   for _ in range(3):
    if self.r.random()>=.5:self.draw(source='Rhystic Study')
  if self.has('Esper Sentinel'):
   for _ in range(3):
    if self.r.random()>=.5:self.draw(source='Esper Sentinel')
  if self.has('Archivist of Oghma') and self.turn%2==0:self.draw(source='Archivist of Oghma')
  if self.has('The Queen of Dale'):
   for _ in range(3):
    self.draw(source='The Queen of Dale')
    non=[n for n in self.hand if not land(n)]
    if non:
     x=min(non,key=self.bottom_score);self.hand.remove(x);self.grave.append(x);self.token()
 def run(self,turns=10):
  for t in range(1,turns+1):
   self.turn=t;self.pool=[];self.glimpse=False;self.used_land=False;self.combat_done=False;self.forth_cast=False
   for p in self.board:
    if not (self.has('Intruder Alarm') and p['cre']):p['tap']=False
    p['buff']=0;p['double']=False;p['haste']=False;p['vigilance']=False
   if self.has("Herald's Horn") and self.lib and iscre(self.lib[-1]) and human(self.lib[-1]):
    self.hand.append(self.lib.pop())
   self.draw();self.say('TURN '+str(t)+' hand '+str(self.hand))
   self.choose_land()
   startdraw=self.draws;startcast=self.casts;spend0=self.mana_spent;gen0=self.mana_generated
   av=self.sources(cmd);avail=sum(max(map(len,opts)) for _,opts,_ in av)
   cols=sorted(set(c for _,opts,_ in av for opt in opts for c in opt if c in 'WURG'))
   self.mainphase();self.pool=[];self.combat();self.combat_done=True
   # postcombat main for remaining resources, respecting no mana from combat
   self.mainphase();self.pool=[]
   if self.monarch:self.draw()
   self.board=[p for p in self.board if not p.get('temp')]
   if self.profile:self.table_events()
   if all(self.has(x) for x in (cmd,'Cloudstone Curio','Earthcraft','Resolute Reinforcements')) and any(p['land'] and p['n']=='Plains' for p in self.board):
    self.combos.add('Aragorn/Curio/Earthcraft/Reinforcements/Plains')
   if self.engine_turn is None and any(self.has(x) for x in ('Katilda, Dawnhart Prime','Heronblade Elite','Inga and Esika','Elven Chorus','Intruder Alarm','Earthcraft')):self.engine_turn=t
   row={'turn':t,'hand':len(self.hand),'creatures':len(self.creatures()),'humans':len(self.humans()),'draws':self.draws-startdraw,'casts':self.casts-startcast,'hp':self.hp[:],'commander_damage':self.cd[:],'untapped_sources':len(self.sources(cmd)),
    'estimated_start_main_mana':avail,'start_main_colors':cols,'mana_spent':self.mana_spent-spend0,
    'mana_generated':self.mana_generated-gen0,'protection_in_hand':[n for n in self.hand if n in {'Boros Charm','Flawless Maneuver','Akroma\'s Will','Galadriel\'s Dismissal','Clever Concealment','Swan Song','Legolas\'s Quick Reflexes'}]}
   self.metrics.append(row)
   if all(h<=0 or d>=21 for h,d in zip(self.hp,self.cd)):
    self.win=t;break
  return self
 def result(self):
  return {'mulls':self.mulls,'opening':self.initial,'commander_turn':self.commander_turn,'commander_opportunity':self.commander_opportunity,'engine_turn':self.engine_turn,'first_kill':self.firstkill,'win':self.win,'triggers':dict(self.triggers),'combo_opportunities':sorted(self.combos),'engine_draws':dict(self.engine_draws),'engine_events':dict(self.engine_events),'cast_log':self.cast_log,'draws':self.draws,'casts':self.casts,'metrics':self.metrics}
