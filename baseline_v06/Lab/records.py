"""Per-slot diagnostic evidence. Missing effects never become measured zero."""
def trace(cards,log):
 rows={key:dict(access=None,played=None,resolved=None,spent=0,damage=0,casts=0) for key in cards}
 ids={}
 for e in log:
  event=e['event'];k=e.get('card');t=e['round']
  if event=='permanent':ids[e['id']]=k
  if event=='damage' and e['source'] in ids:rows[ids[e['source']]]['damage']+=e['amount']
  if k is None:continue
  r=rows[k]
  if event=='access' and r['access'] is None:r['access']=[t,e['source']]
  if event in ('land','cast'):
   if r['played'] is None:r['played']=t
   if event=='cast':r['casts']+=1;r['spent']+=e['cost']
  if event=='resolution' and e['success'] and r['resolved'] is None:r['resolved']=t
 return rows

def require_card_evaluation(game):
 if not game.get('card_evaluation_ready') or len(game.get('records',{}))!=100:
  raise ValueError('Incomplete measurements. Card ranking and optimisation are disabled.')
