"""Canonical Aragorn deck for new tests. Historical benchmarks retain their original lists."""
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
_cards=[line[2:] for line in (P/'Aragorn_Main_Deckliste.txt').read_text().splitlines() if line.startswith('1 ')]
COMMANDER='Aragorn, the Uniter'
assert _cards.count(COMMANDER)==1 and len(_cards)==100
MAIN_DECK=tuple(n for n in _cards if n!=COMMANDER)
assert len(MAIN_DECK)==99 and Counter(MAIN_DECK)['Plains']==1
assert {'Archivist of Oghma','Horn of Gondor'}<=set(MAIN_DECK)
assert not {'Skullclamp','Glimpse of Nature',"Spara's Headquarters"}&set(MAIN_DECK)
