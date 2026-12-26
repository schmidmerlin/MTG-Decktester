import json
from pathlib import Path
P=Path(__file__).parent
raw=json.loads((P/'cards.json').read_text()); aliases=json.loads((P/'aliases.json').read_text())
cards={k:v for k,v in raw.items()}
for k,v in raw.items():
 if ' // ' in k:cards[k.split(' // ')[0]]=v
for a,b in aliases.items():cards[a]=cards[b]
s=(P/'submitted.txt').read_text()
a,b=s.split('\nSIDEBOARD:');b,c=b.split('\nCOMMANDER:')
parse=lambda x:[l[2:] for l in x.splitlines() if l.startswith('1 ')]
main=parse(a);side=parse(b);cmd=parse(c)[0]
def card(n):return cards[n]
def front(n):return card(n).get('card_faces',[card(n)])[0]
def typ(n):return front(n)['type_line']
def oracle(n):return front(n).get('oracle_text','')
def mv(n):return card(n)['cmc']
def cost(n):return front(n)['mana_cost']
def colors(n):return card(n)['color_identity']
cards.update(json.loads((P/'extra_cards.json').read_text()))
for path in P.glob('*.scry'):
 data=json.loads(path.read_text());cards[data['name']]=data
TP="Teferi's Protection";HI='Heroic Intervention';DT="Dawn's Truce"
for n,c in [(TP,'W'),(HI,'G'),(DT,'W'),('Farseek','G'),('Three Visits','G')]:
 m=3 if n==TP else 2
 cards[n]=dict(name=n,mana_cost='{'+str(m-1)+'}{'+c+'}',cmc=m,colors=[c],color_identity=[c],type_line='Instant' if n in (TP,HI,DT) else 'Sorcery',oracle_text='')
from functools import cache
for key in ['typ','mv','front','cost','oracle']:globals()[key]=cache(globals()[key])
EV='Enduring Vitality';SH='Shang-Chi, Master of Kung Fu';PD='Paladin Danse, Steel Maverick';CR='Concordant Crossroads';ER='Erode';TOR='The One Ring'
for n,co,ty,pt,kw in [(EV,'1GG','Enchantment Creature — Elk Glimmer',3,'Vigilance'),(SH,'1G','Legendary Creature — Human Warrior Hero',2,''),(PD,'2W','Legendary Artifact Creature — Synth Knight',3,'Vigilance, Lifelink'),(ER,'W','Instant',0,''),(CR,'G','World Enchantment',0,'')]:
 c=sorted(set(co)&set('WURG'));cards[n]=dict(name=n,colors=c,color_identity=c,mana_cost=''.join('{'+x+'}' for x in co),cmc=sum(int(x) if x.isdigit() else 1 for x in co),type_line=ty,power=pt,toughness=pt,oracle_text=kw)
