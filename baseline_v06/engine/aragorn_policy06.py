"""Aragorn-specific action preferences. Card rules live in card06.py."""
import sim
GAL='Galadriel, Light of Valinor'
SEL='Selvala, Heart of the Wilds'
class AragornPolicy06:
 def priority(g,n):
  if n==SEL:return 10 if g.turn<=4 else 7
  if n==GAL:return 9 if any(sim.iscre(x) for x in g.hand if x!=n) else 5
  return super().priority(n)
 def mainphase(g):
  super().mainphase()
  if g.combat_done and g.has('Lightning Greaves'):
   targets=g.creatures()
   if targets:
    x=max(targets,key=lambda q:(q['n'] in (GAL,SEL,'Kyler, Sigardian Emissary','Jetmir, Nexus of Revels','Chulane, Teller of Tales','Enduring Vitality'),g.effective_power(q)))
    g.greaves_id=x['id']
    if hasattr(g,'table'):g.table.note('greaves_protect',card=x['n'])
 def combat(g):
  if g.has('Lightning Greaves') and not g.haste():
   opts=[q for q in g.creatures() if not q['tap'] and not g.ready(q)]
   if opts:
    x=max(opts,key=lambda q:(q['n']==sim.cmd,g.effective_power(q)))
    g.greaves_id=x['id'];g.table.note('greaves_haste',card=x['n'])
  super().combat()
