import argparse, csv, gzip, json, collections, sys
from pathlib import Path
from unittest.mock import patch
from projects.gandalf.pool_cards import PoolCards
from projects.gandalf.strategy import StrategicPilot
from projects.gandalf import run_b3
from projects.gandalf.run_pool import observations
from projects.gandalf.pool_review import zones

names = {'Step Through', 'Gifts Ungiven', 'Brain Freeze', 'Dragonstorm'}
class Replay(PoolCards, StrategicPilot):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        from projects.gandalf.pool_review import data
        self.data.update(data())
        self.card_resolutions = []
    def resolve_spell(self, key, plan):
        if key not in names:
            return super().resolve_spell(key, plan)
        before = {p.uid for p in self.pieces(0)}
        hand, grave = set(self.hand), set(self.graveyard)
        lib = list(self.library)
        mills = dict(getattr(self, 'opponent_library', {i:90 for i in range(1,4)}))
        result = super().resolve_spell(key, plan)
        after = [self.permanent_name(p) for p in self.pieces(0) if p.uid not in before]
        new_mills = dict(getattr(self, 'opponent_library', {}))
        self.card_resolutions.append(dict(card=key, new_permanents=after,
            hand_added=sorted(set(self.hand)-hand), grave_added=sorted(set(self.graveyard)-grave),
            library_removed=sorted(set(lib)-set(self.library)),
            milled=sum(mills.values())-sum(new_mills.values()) if key=='Brain Freeze' else None))
        return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args=parser.parse_args()
    base=Path(__file__).resolve().parent / 'results/pool_b3_exploration'
    manifest=json.load((base/'manifest.json').open()); blocks={b['id']:b for b in manifest['blocks']}
    with gzip.open(base/'games.jsonl.gz','rt') as f: games=[json.loads(s) for s in f]
    chosen={g['seed']:g for g in games if 'Dragonstorm' in g['played']}
    for n in names-{'Dragonstorm'}:
        for g in [g for g in games if n in g['played']][:8]:
            chosen[g['seed']]=g
    z=zones(); original=z['Maindeck']; commander=z['Commander']
    # Capture the table instance without modifying game decisions.
    instances=[]
    class Captured(Replay):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw); instances.append(self)
    out=[]
    for seed,g in sorted(chosen.items()):
        b=blocks[g['block']]
        main=[n for n in original if n not in b['removed']]+b['added']
        with patch.object(run_b3,'deck',return_value=dict(z,Maindeck=main)):
            result=run_b3.game(seed,g['seat'],Captured)
        t=instances.pop()
        obs=observations(result,set(main+commander))
        match=result['outcome']==g['outcome'] and all(obs[k]==set(g[k]) for k in obs)
        out.append(dict(seed=seed,block=g['block'],outcome=result['outcome'],historical=g['outcome'],
                        observations_match=match,resolutions=t.card_resolutions))
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    print('games',len(out),'exact observation matches',sum(x['observations_match'] for x in out))
    for n in sorted(names):
        rs=[r for g in out for r in g['resolutions'] if r['card']==n]
        print(n,'resolutions',len(rs),'permanents',collections.Counter(p for r in rs for p in r['new_permanents']),
              'mill',collections.Counter(r['milled'] for r in rs))


if __name__ == "__main__":
    main()
