"""Collect instructions for review before implementing a deck adapter."""
import csv,sys,json
from pathlib import Path
from pilot import load
ROOT=Path(__file__).resolve().parent/'instructions'
def select(names,profile=None):
 files=['general_Play','cards_Reusable','protocol_Measurement']
 if profile:
  if profile not in ('Kastral','Aragorn'):raise ValueError(profile)
  files.append('profile_'+profile)
 for f in files:
  with (ROOT/(f+'.csv')).open(encoding='utf8') as stream:
   for r in csv.DictReader(stream):
    if f!='cards_Reusable' or r['Applies when / card'] in names:yield r
if __name__=='__main__':
 print(json.dumps(list(select({v['name'] for v in load(sys.argv[1]).values()},*sys.argv[2:])),indent=2))
