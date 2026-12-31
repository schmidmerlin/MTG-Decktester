"""Compare two recorded tutor runs. Does not simulate games."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from projects.zurgo.tutor_targets import TUTOR_TARGETS

VALID={'win','loss','draw'}

def rows(folder,tutor):
    with gzip.open(folder/'games'/(tutor.replace(' ','_')+'.jsonl.gz'),'rt') as f:
        return [json.loads(line) for line in f]

def csv_out(path,records):
    if not records:return
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        w.writeheader();w.writerows(records)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path);p.add_argument('new',type=Path)
    a=p.parse_args()
    old=json.loads((a.old/'manifest.json').read_text())
    new=json.loads((a.new/'manifest.json').read_text())
    for k in ('tutors','cuts','seed','deck_sha256','target_t4','cut_schedule'):
        if old[k]!=new[k]:raise ValueError('Different design: '+k)
    comparisons=[];targets=[]
    for t in new['tutors']:
        before=rows(a.old,t);after=rows(a.new,t)
        def valid(rs):return [r for r in rs if r['outcome'] in VALID]
        oldv,newv=valid(before),valid(after)
        out=dict(tutor=t)
        for label,rs in [('old',oldv),('new',newv)]:
            out[label+'_games']=len(rs)
            for m in ('drawn','played','t4'):
                subset=[r for r in rs if t in r.get(m,[])]
                wins=sum(r['outcome']=='win' for r in subset)
                out[label+'_'+m+'_n']=len(subset)
                out[label+'_'+m+'_wins']=wins
                out[label+'_'+m+'_wr']=100*wins/len(subset) if subset else ''
            out[label+'_search_games']=sum(bool(r.get('searches')) for r in rs)
            out[label+'_outside_whitelist']=sum(any(n not in TUTOR_TARGETS for n in r.get('searches',[])) for r in rs)
            out[label+'_target_play_games']=sum(bool(r.get('target_played')) for r in rs)
            counts=defaultdict(Counter)
            for r in rs:
                for phase,key in [('searched','searches'),('played','target_played')]:
                    for n in set(r.get(key,[])):
                        counts[n].update({phase+'_n':1,phase+'_wins':int(r['outcome']=='win')})
            for n,c in sorted(counts.items()):
                targets.append(dict(tutor=t,version=label,target=n,
                    searched_n=c['searched_n'],searched_wins=c['searched_wins'],
                    played_n=c['played_n'],played_wins=c['played_wins']))
        # Match only identical valid seeds; selection and play can diverge.
        pairs=[(x,y) for x,y in zip(before,after) if x['outcome'] in VALID
               and y['outcome'] in VALID and x['seed']==y['seed'] and x['cut']==y['cut']]
        out['matched_games']=len(pairs)
        out['matched_deck_win_change_pp']=100*sum(int(y['outcome']=='win')-int(x['outcome']=='win')
                                                   for x,y in pairs)/len(pairs) if pairs else ''
        out['both_searched']=sum(bool(x.get('searches')) and bool(y.get('searches')) for x,y in pairs)
        out['changed_search_targets']=sum(bool(x.get('searches')) and bool(y.get('searches'))
                                         and set(x['searches'])!=set(y['searches']) for x,y in pairs)
        comparisons.append(out)
    csv_out(a.new/'comparison.csv',comparisons)
    csv_out(a.new/'target_comparison.csv',targets)
    if any(r['new_outside_whitelist'] for r in comparisons):
        raise SystemExit('Unexpected non-whitelisted search in new run')
    for r in comparisons:
        print(r['tutor'], 'Drawn',(round(r['old_drawn_wr'],1),round(r['new_drawn_wr'],1)),
              'T4',r['old_t4_wins'],r['new_t4_wins'],
              'outside',r['old_outside_whitelist'],r['new_outside_whitelist'])
if __name__=='__main__':main()
