from config import *
labels=['Länder','Mana / Ramp','Interaction und Protection','Creatures','Other Utility']
def names(s):
 a=[]
 for q in s.split('|'):
  m=[n for n in pool if n.startswith(q)]
  assert len(m)==1,(q,m)
  a+=m
 return set(a)
mana=names("Arcane Signet|Avacyn's Pilgrim|Birds of Paradise|Bloom Tender|Delighted Halfling|Enduring Vitality|Heronblade Elite|Inga and Esika|Katilda|Kinnan|Nature's Lore|Noble Hierarch|Sol Ring|Three Visits")
inter=names("Arcane Denial|Aura Shards|Boromir|Boros Charm|Containment Priest|Dennick|Drannith|Erode|Fierce Guardianship|Flawless Maneuver|Get Lost|Heroic Intervention|Lavinia|Legolas|Lightning Greaves|Mother of Runes|Paladin Danse|Path to Exile|Resculpt|Swan Song|Swords to Plowshares|Teferi|Thalia")
def cat(n):return 0 if landopt(n) else 1 if n in mana else 2 if n in inter else 3 if iscre(n) else 4
