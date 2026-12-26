from run109 import *
TR='Triumph of the Hordes';TS="Tamiyo's Safekeeping";SL='Silence';INS='Thraben Inspector';EL='Llanowar Elves';EM='Elvish Mystic'
for n,c,m,co,t in [(TR,'{2}{G}{G}',4,'G','Sorcery'),(TS,'{G}',1,'G','Instant'),(SL,'{W}',1,'W','Instant'),(INS,'{W}',1,'W','Creature — Human Soldier')]:
 cards[n]=dict(name=n,mana_cost=c,cmc=m,colors=list(co),color_identity=list(co),type_line=t,oracle_text='',power=1,toughness=2)
DORK.update({EL:'G',EM:'G'});ACCEL.update([EL,EM]);cheap.update([EL,EM,INS,ch]);instants.update([SL,TS,ak])
variants={'B4':{}}
for tag,out in [('Lore',"Nature's Lore"),('Visits','Three Visits'),('Signet','Arcane Signet')]:
 for lab,n in [('Elf',EL),('Inspector',INS),('Champion',ch)]:variants[tag+'_'+lab]={out:n}
for tag,n in [('Triumph',TR),('Akroma',ak),('Stampede',stamp)]:
 for lab,out in [('Appeal','Mass Appeal'),('Charm',BC)]:variants[tag+'_'+lab]={out:n}
for lab,out in [('Charm',BC),('Danse',PD),('Legolas',LR),('GetLost','Get Lost')]:variants['Tamiyo_'+lab]={out:TS}
for lab,out in [('Charm',BC),('Denial',den),('GetLost','Get Lost')]:variants['Silence_'+lab]={out:SL}
def library(name):
 v=variants[name];d=[v.get(x,x) for x in deck]
 assert all(k in deck and n not in deck for k,n in v.items())
 assert len(d)==108 and len(set(d))==106 and sum(map(landopt,d))==41
 return d
for name in variants:library(name)
def wt(t):return 1 if t<=12 else .5 if t<16 else .25
def stage(t):return 'T1-12' if t<=12 else 'T13-15' if t<16 else 'T16+'
SWORDS='Swords to Plowshares';PATH='Path to Exile';BEAST='Beast Within';CHAOS='Chaos Warp';GIFT='Generous Gift';TROPHY="Assassin's Trophy";UNMAKE='Anguished Unmaking';ACT='Blasphemous Act';TOX='Toxic Deluge';RIFT='Cyclonic Rift'
# Frequency in the entire B4 field, not just decks eligible by colour.
rates={SWORDS:1020/3480,PATH:795/3480,BEAST:541/3480,CHAOS:506/3480,TROPHY:309/3480,UNMAKE:235/3480,GIFT:.10,ACT:646/3480,TOX:407/3480,RIFT:.135}
mass={ACT,TOX,RIFT}
costs={SWORDS:1,PATH:1,TROPHY:2,BEAST:3,GIFT:3,UNMAKE:3,CHAOS:3,RIFT:2}
def sample(s,i):
 r=random.Random(6011773*s+31*i+794);positions=r.sample(range(1,100),len(rates))
 return {n:p for (n,v),p in zip(rates.items(),positions) if r.random()<v}
