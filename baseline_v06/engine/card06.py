"""Card-specific corrections for the supplied December 25 Aragorn list."""
from collections import Counter
import common,sim
GAL='Galadriel, Light of Valinor'
SEL='Selvala, Heart of the Wilds'
YAV='Yavimaya, Cradle of Growth'
for n,cost,typ,pt,cols,text in [
 (GAL,'{2}{G}{W}{U}','Legendary Creature — Elf Noble',3,['G','W','U'],'Alliance — Whenever another creature you control enters, choose one that has not been chosen this turn.'),
 (SEL,'{1}{G}{G}','Legendary Creature — Elf Scout',2,['G'],'Whenever another creature enters, its controller may draw if its power is greatest.'),
 (YAV,'','Legendary Land',0,[],'Each land is a Forest in addition to its other land types.'),
 ('Bloodstained Mire','','Land',0,[],'Pay 1 life, sacrifice: Search for a Swamp or Mountain.')]:
 common.cards[n]=dict(name=n,mana_cost=cost,type_line=typ,power=str(pt),toughness=str(3 if n==SEL else pt),colors=cols,color_identity=cols,cmc=5 if n==GAL else 3 if n==SEL else 0,oracle_text=text)
sim.LANDS[YAV]='G';sim.FETCH['Bloodstained Mire']=('Swamp','Mountain')
from aragorn_policy06 import AragornPolicy06
class Cards06(AragornPolicy06):
 def land_options(g,p,forcard=None):
  opts,restrict=super().land_options(p,forcard)
  if g.has(YAV):
   if p['n']=='Hushwood Verge':opts=list(set(opts)|{'W'})
   opts=list(dict.fromkeys(list(opts)+['G']))
   # Green is an unrestricted additional basic land ability.
   if restrict:opts=[o for o in opts if o=='G' or not restrict or forcard and (restrict!='human' or sim.human(forcard))]
  return opts,restrict
 def enter_cre(g,p):
  super().enter_cre(p)
  if g.orb:return
  for src in g.permanents(GAL):
   if src is p:continue
   key=(g.round,getattr(getattr(g,'table',None),'active',0))
   if src.get('galturn')!=key:src['galturn']=key;src['galused']=set()
   used=src['galused']
   opts=['draw','mana','counters'] if len(g.hand)<3 else ['mana','draw','counters']
   for _ in range(1): # Throne names Human in this pilot. Galadriel is an Elf.
    mode=next((m for m in opts if m not in used),None)
    if mode is None:break
    used.add(mode)
    if mode=='draw':
     # Scry only legally revealed top two. Basic heuristic keeps spells unless land short.
     top=g.lib[-2:];g.lib=g.lib[:-len(top)] if top else g.lib
     bottom=[n for n in top if sim.landopt(n) and sum(q['land'] for q in g.board)>=4]
     keep=[n for n in top if not (sim.landopt(n) and sum(q['land'] for q in g.board)>=4)]
     g.lib=bottom+g.lib+keep
     g.draw(source=GAL)
    elif mode=='mana':
     g.pool+=list('GGG');g.floats += [Counter({GAL:1}) for _ in range(3)]
    else:
     for q in g.creatures():q['counters']+=1
    g.table.note('card_mode',card=GAL,mode=mode)
  if g.has(SEL) and p['n']!=SEL:
   others=[g.effective_power(q) for q in g.creatures() if q is not p]
   others += [u.power for u in g.table.units() if g.table.owner(u)!=0]
   if g.effective_power(p)>max(others,default=-1):g.draw(source=SEL)
 def extra_actions(g):
  if g.has('Lightning Greaves'):
   opts=[p for p in g.permanents(SEL) if not p['tap'] and not g.ready(p)]
   if opts and g.hand:g.greaves_id=opts[0]['id'];g.table.note('greaves_haste',card=SEL);return True
  for p in g.permanents(SEL):
   if p['tap'] or not g.ready(p):continue
   amount=max([g.effective_power(q) for q in g.creatures()] or [0])
   if amount<2 or len(g.pool)>=5 or not g.hand:continue
   p['tap']=True
   old=g.extraCost;g.extraCost=(0,['G'],[])
   plan=g.payment('Swan Song');g.extraCost=old
   if plan:
    g.pay(plan)
    needs=Counter(c for n in g.hand for c in sim.spellcols(n))
    colors=sorted('WURG',key=lambda c:-needs[c])
    out=[colors[i%4] for i in range(amount)]
    if g.has('Kinnan, Bonder Prodigy'):out.append(out[0])
    g.pool+=out;g.floats += [Counter({SEL:1}) for _ in out]
    g.table.note('mana_activation',card=SEL,amount=len(out),cost=1)
    return True
   p['tap']=False
  return super().extra_actions()
 def sources(g,n):
  result=super().sources(n)
  if g.has(YAV):
   out=[]
   for p,opts,restriction in result:
    if p is not None and p['land']:
     # Existing restricted ability remains separately constrained by parent.
     opts=tuple(dict.fromkeys(opts+('G',)))
     if restriction in ('human','legend','creature'):restriction=''
    out.append((p,opts,restriction))
   result=out
  return result
