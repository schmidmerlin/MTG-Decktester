"""Extend only draw deficits caused by excluded turn-limit games."""
import gzip
import json
import random
from pathlib import Path
from unittest.mock import patch
from . import run_b3
from .pool_review import zones
from .run_pool import observations
from .throughput_loop_policy import LoopSafePilot
from .replay_report_access import access_events


def run(source,dest):
    spec=json.loads((source/"manifest.json").read_text())
    z=zones()
    with gzip.open(dest/"extensions.jsonl.gz","wt") as out:
        for i,card in enumerate(spec["candidates"]):
            with gzip.open(source/f"candidate-{i:02d}.jsonl.gz","rt") as f:
                rows=[json.loads(l) for l in f]
            n=sum(card in r["drawn"] and r["outcome"] in ("win","loss","draw") for r in rows)
            rng=random.Random(804123+i)
            for _ in rows:rng.choice(spec["eligible"])
            j=len(rows)
            while n<spec["target_draws"]:
                cut=rng.choice(spec["eligible"])
                main=[c for c in spec["main"] if c!=cut]+[card]
                seed=spec["seed_start"]+i*100000+j
                with patch.object(run_b3,"deck",return_value=dict(z,Maindeck=main)):
                    g=run_b3.game(seed,j%4,LoopSafePilot)
                names=set(main)|set(z["Commander"])
                seen=observations(g,names)
                row=dict(candidate=card,seed=seed,seat=j%4,cut=cut,outcome=g["outcome"],
                         **{k:sorted(v) for k,v in seen.items()},
                         sources=access_events(g["events"],names))
                out.write(json.dumps(row,separators=(",",":"))+"\n")
                n+=card in seen["drawn"] and g["outcome"] in ("win","loss","draw")
                j+=1
                if j>5000:raise RuntimeError("Draw safety limit exceeded")


if __name__=="__main__":
    import sys
    run(Path(sys.argv[1]),Path(sys.argv[2]))
