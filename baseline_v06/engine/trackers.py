"""Pure per-threat and per-turn accounting. No model decisions."""
from collections import Counter,defaultdict
class Tracking:
 def __init__(self):
  self.turns=defaultdict(Counter); self.creatures=Counter();self.spells=Counter()
  self.options=defaultdict(Counter); self.windows=Counter()
 def pay(self,turn,credit,own):
  self.turns[turn if own else 0].update(credit)
 def cast(self,t,creature):
  self.spells[t]+=1;self.creatures[t]+=int(creature)
 def window(self,kind,answers,key=(),tokens=()):
  # ids of threatened objects. A unique rescue is stronger than merely being one alternative.
  hits={x:set(y) for x,y in answers.items() if y}
  freq=Counter(j for targets in hits.values() for j in targets)
  self.windows[kind,'events']+=1
  self.windows[kind,'options'+str(min(2,len(hits)))]+=1
  for x,targets in hits.items():
   row=self.options[kind,x]
   row['legal']+=1
   row['alone']+=int(len(hits)==1)
   row['uniqueObjects']+=sum(freq[j]==1 for j in targets)
   if kind in ('spot','destroy','exile','damage13','minusX','bounce'):
    row['possibleCards']+=len(targets-set(tokens))
    row['possibleTokens']+=len(targets & set(tokens))
    row['possibleKey']+=len(targets & set(key))
 def export(self):
  bins=defaultdict(Counter)
  for t,v in self.turns.items():
   bins['opponent' if not t else str(self.creatures[t])].update(v)
  return dict(manaByCasts=dict(bins),creatureTurns=dict(Counter(self.creatures[t] for t in self.spells)),windows=[[k,x,n] for (k,x),n in self.windows.items()],answers=[[k,x,dict(count)] for (k,x),count in self.options.items()])
