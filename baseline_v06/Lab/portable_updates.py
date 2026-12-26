"""Portable V28/V29 opponent traits and permanent-type representation."""
import random
class PortableUpdates:
 def add(self,i,kind,power=0,tough=0,traits=(),commander=False,token=False):
  ar=self.players[i].archetype
  r=random.Random(self.seed*1000003+(self.uid+1)*101+i*17)
  if i and kind=='unit' and not commander and not {'flying','reach'}&set(traits) and ar in ('aggro','stompy','control_combo','voltron'):
   u=r.random()
   if self.players[i].turns>=7 and u<{'stompy':.08,'control_combo':.05,'voltron':.05}.get(ar,0):
    power=tough=5;traits=tuple(t for t in traits if t!='trample')+('flying',)
   elif ar=='aggro' and power==tough==2 and u<.25:power=tough=1;traits+=('flying',);token=True
   elif ar=='stompy' and 4<=power<=6 and u<.30:traits+=('reach',)
  x=super().add(i,kind,power,tough,traits,commander,token)
  x.card_types={'creature'} if kind=='unit' else {'artifact'} if kind in ('gear','mana_rock') else {'enchantment'} if r.random()<.5 else {'artifact'}
  if i and kind=='unit' and not token:
   a,e={'aggro':(.06,.10),'stompy':(.10,.05),'control_combo':(.12,.08),'voltron':(.04,.15)}.get(ar,(0,0))
   u=r.random()
   if u<a:x.card_types.add('artifact')
   elif u<a+e:x.card_types.add('enchantment')
  if i and kind=='unit' and not set(x.traits)&{'white','blue','black','red','green'}:
   colors={'board':('white',),'ramp':('green',),'artifacts':(),'graveyard':('black',),'spells':('blue',),'control':('blue',),'aggro':('white',),'stompy':('green',),'control_combo':('blue',),'voltron':('white',)}[ar]
   x.traits+=colors;x.base_traits=x.traits
  return x


def modeled_spell_types(action, combo_line=None):
 """Types of the abstract spell represented by an action, or no spell."""
 types={
  'routine':('sorcery',), 'reanimate':('sorcery',),
  'remove':('instant',), 'counter':('instant',), 'wipe':('sorcery',),
  'ramp':('artifact',), 'draw':('sorcery',), 'gear':('artifact',),
  'part':('artifact',), 'engine':('enchantment',), 'stax':('enchantment',),
  'fort':('enchantment',), 'board_buff':('sorcery',),
  'combat_Assault':('enchantment',), 'combat_Sword':('artifact',),
  'Will':('instant',), 'stop_combo':('instant',),
  'unit':('creature',), 'commander':('creature',), 'Aurelia':('creature',),
 }
 if action=='combo':
  return ('sorcery',) if combo_line in ('spell','grave','reanimate','free') else (
         ('artifact',) if combo_line=='artifact' else ())
 return types.get(action,())


def is_noncreature_spell(action, combo_line=None):
 types=modeled_spell_types(action,combo_line)
 return bool(types) and 'creature' not in types and 'land' not in types
