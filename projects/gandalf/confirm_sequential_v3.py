"""Use the reserved 600 games to check the best inconclusive sequential signal."""
import json
from concurrent.futures import ProcessPoolExecutor
from .audit import HERE
from .run_sequential_v3 import run_arm, paired, VALIDATION_SEED, N

def main():
    out=HERE/"results/sequential-v3-b3-n300"
    path=out/"manifest.json"
    m=json.loads(path.read_text())
    assert m["games"]==1800 and not any(s["accepted"] for s in m["steps"])
    best=max(m["steps"],key=lambda s:s["comparison"]["delta_pp"])
    assert best["comparison"]["delta_pp"]>=2
    original=m["reference"]
    trial=[best["incoming"] if n==best["outgoing"] else n for n in original]
    with ProcessPoolExecutor(max_workers=5) as pool:
        a,ma=run_arm(pool,out,"validation-base",original,VALIDATION_SEED)
        b,mb=run_arm(pool,out,"validation-candidate",trial,VALIDATION_SEED)
    m["games"]+=2*N
    m["validation"]=dict(type="fresh confirmation of strongest inconclusive candidate",
        incoming=best["incoming"],outgoing=best["outgoing"],comparison=paired(a,b),
        baseline=ma,candidate=mb)
    m["status"]="complete; no confirmed deck changes"
    path.write_text(json.dumps(m,indent=2)+"\n")
    print(json.dumps(m["validation"]))
if __name__=="__main__":main()
