import json,csv,collections,statistics,math,html
from pathlib import Path
from aragorn_main import MAIN_DECK,COMMANDER
import categories
from card06 import SEL,GAL
rows=[json.loads(l) for l in open('aragorn06.jsonl')]
assert len(rows)==300 and all(x['outcome']!='error' for x in rows)
def interval(w,n):
 if not n:return ''
 p=w/n;z=1.96;d=1+z*z/n;m=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return f'{100*(m-h):.1f}–{100*(m+h):.1f}%'
def stats(matches):
 n=len(matches);w=sum(x['outcome']=='win' for x in matches)
 return n,w,round(100*w/n,2) if n else '',interval(w,n)
access={}
for x in rows:
 ev=x['events'];natural=set(ev[0]['cards']);early=set(natural);played=set();pressure=set();board=set();urgent=set();tutor=set()
 for e in ev:
  if e['event']=='drawcard':
   n=e['card'];natural.add(n)
   if e['round']<=4:early.add(n)
   flags=e.get('pressure',{})
   if flags.get('under_pressure'):pressure.add(n)
   if flags.get('immediate'):urgent.add(n)
   if flags.get('board'):board.add(n)
  if e['event'] in ('castcard','drop'):played.add(e['card'])
  if e['event']=='accesscard' and e.get('source')=='tutor':tutor.add(e['card'])
 access[x['seed']]=dict(natural=natural,early=early,played=played,pressure=pressure,board=board,urgent=urgent,tutor=tutor)
out=[]
for n in [*MAIN_DECK,COMMANDER]:
 group='Commander' if n==COMMANDER else 'Mana / Ramp' if n==SEL or n in ('Llanowar Elves','Elvish Mystic','Fyndhorn Elves') else categories.labels[categories.cat(n)]
 a=dict(Card=n,Category=group)
 for key,label in [('natural','Drawn'),('played','Played'),('early','T4'),('pressure','Pressure'),('urgent','Immediate'),('board','Board deficit'),('tutor','Tutored')]:
  games=[x for x in rows if n in access[x['seed']][key]]
  total,w,wr,ci=stats(games)
  a.update({label+' N':total,label+' wins':w,label+' WR':wr,label+' CI':ci})
 won=[x['round'] for x in rows if x['outcome']=='win' and n in access[x['seed']]['natural']]
 a['Avg winning turn when drawn']=round(statistics.mean(won),2) if won else ''
 out.append(a)
for key in ('Drawn','Played','T4'):
 eligible=[a for a in out if a[key+' N']>=20 and a['Card']!=COMMANDER]
 for a in out:a[key+' rank']=1+sum(b[key+' WR']>a[key+' WR'] for b in eligible) if a in eligible else ''
for a in out:
 a['Rank sum']=sum(a[k+' rank'] for k in ('Drawn','Played','T4')) if all(a[k+' rank']!='' for k in ('Drawn','Played','T4')) else ''
out.sort(key=lambda a:(a['Rank sum'] if a['Rank sum']!='' else 9999,a['Card']))
with open('Aragorn_v06_All_Cards.csv','w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,out[0]);w.writeheader();w.writerows(out)
pod=collections.Counter(k for x in rows for k in x['pod'])
events=[e for x in rows for e in x['events']]
pressuregames=[x for x in rows if any(e['event']=='pressure_state' and e['under_pressure'] for e in x['events'])]
aurelia_games=[x for x in rows if any(e['event']=='aurelia_trigger' for e in x['events'])]
result=dict(outcomes=dict(collections.Counter(x['outcome'] for x in rows)),winrate=stats(rows)[2],interval=stats(rows)[3],opponent_appearances=dict(pod),seat_counts=dict(collections.Counter(x['seat'] for x in rows)),mean_round=statistics.mean(x['round'] for x in rows),avg_winning_round=statistics.mean(x['round'] for x in rows if x['outcome']=='win'),pressure_games=stats(pressuregames),aurelia_games=stats(aurelia_games),events=dict(collections.Counter(e['event'] for e in events)),routes=dict(collections.Counter(x['route'] for x in rows)),pilot_losses={})
for reason in ['life','commander_damage']:
 result['pilot_losses'][reason]=sum(any(e['event']=='eliminated' and e['player']==0 and e['cause']==reason for e in x['events']) for x in rows)
Path('Aragorn_v06_Summary.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='events'},indent=2))
# A small static report with all cards first, followed by category lists.
colors={'Länder':'#e5e7eb','Mana / Ramp':'#d5ead6','Interaction und Protection':'#e7ddf3','Creatures':'white','Other Utility':'#dce9f4','Commander':'#ffe3ac'}
cols=['Card','Category','Drawn WR','Drawn N','Played WR','Played N','T4 WR','T4 N','Pressure WR','Pressure N','Rank sum']
def table(rs):
 return '<table><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in cols)+'</tr>'+''.join('<tr style="background:'+colors.get(a['Category'],'white')+'">'+''.join('<td>'+html.escape(str(a[c]))+'</td>' for c in cols)+'</tr>' for a in rs)+'</table>'
h='<html><meta charset="utf-8"><title>Aragorn v0.6</title><style>body{font:15px system-ui}table{border-collapse:collapse}td,th{padding:5px;border:1px solid #ccc;text-align:right}td:first-child{text-align:left}</style><h1>Aragorn v0.6</h1><p>300 B4 games, 115 wins (38.3%). Unweighted. See the report for model limitations. Cards require 20 observations in a condition for a rank. Pressure rates are descriptive and often have small samples. T4 includes the kept hand and natural draws through turn four. Played includes attempted spells even if countered and land plays. Tutor-only access is separate.</p><h2>All cards</h2>'+table(out)
for g in sorted({a['Category'] for a in out}):h+='<h2>'+g+'</h2>'+table([a for a in out if a['Category']==g])
Path('Aragorn_v06_All_Cards.html').write_text(h+'</html>')
