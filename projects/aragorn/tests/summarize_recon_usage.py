"""Summarise a passive replay of the existing Recon review."""
import argparse
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('audit',type=Path);p.add_argument('source',type=Path)
    a=p.parse_args()
    def read(path):
        with gzip.open(path,'rt') as f:return {(r['arm'],r['index']):r for r in map(json.loads,f)}
    rows=read(a.audit/'games.jsonl.gz'); original=read(a.source/'games.jsonl.gz')
    if set(rows)!=set(original):raise ValueError('Incomplete replay')
    mismatches=[k for k,r in rows.items() if r['outcome']!=original[k]['outcome']]
    valid=('win','loss','draw')
    arms={}
    for arm in dict.fromkeys(k for k,i in rows):
        rr=[r for (k,i),r in rows.items() if k==arm and r['outcome'] in valid]
        u=Counter();m=Counter()
        for r in rr:u.update(r.get('usage',{}));m.update(r.get('metrics',{}))
        arms[arm]=dict(valid=len(rr),usage=dict(u),metrics=dict(m),
            games_cast=sum(r.get('usage',{}).get('casts',0)>0 for r in rr),
            games_withdrawal=sum(r.get('metrics',{}).get('withdrawals',0)>0 for r in rr),
            games_mana_after_untap=sum(r.get('metrics',{}).get('mana_activations_after_untap',0)>0 for r in rr))
    splits={}
    for arm in ('A2_new','D1_new'):
        groups=defaultdict(Counter)
        for (k,i),r in rows.items():
            if k!=arm:continue
            b=rows['R0',i]
            if r['outcome'] not in valid or b['outcome'] not in valid:continue
            c=groups['cast' if r.get('usage',{}).get('casts',0) else 'not_cast']
            c['pairs']+=1;c['base_wins']+=b['outcome']=='win';c['swap_wins']+=r['outcome']=='win'
            c['base_only']+=b['outcome']=='win' and r['outcome']!='win'
            c['swap_only']+=r['outcome']=='win' and b['outcome']!='win'
        splits[arm]={k:dict(v) for k,v in groups.items()}
    out=dict(outcome_mismatches=mismatches,arms=arms,paired_outcomes_by_cast=splits,
        notes='Only completed games. Attackers counted at declaration. Capacity is an upper bound on unrestricted untapped sources and floating mana after payment. Cast-conditioned comparisons are descriptive.')
    (a.audit/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
