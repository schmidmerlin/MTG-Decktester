"""Complete reporting from recorded fetch games without simulating new games."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from .alpha_pilot import AlphaPilot
from .strategy import RAMP

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    a=p.parse_args();folder=a.run
    decks=json.loads((folder/'selection.json').read_text())['decks']
    pilot=AlphaPilot()
    comps=defaultdict(Counter);usage=Counter();outcomes=Counter();seeds=set()
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        for line in f:
            g=json.loads(line);arm=g['arm'];outcomes[g['outcome']]+=1
            key=arm,g['seed']
            assert key not in seeds;seeds.add(key)
            if g['outcome'] not in ('win','loss','draw'):continue
            deck=decks[arm]
            for metric,count in [('lands',sum(pilot.is_land_option(n) for n in deck)),
                ('ramp',sum(n in RAMP for n in deck)),
                ('creatures',sum('Creature' in pilot.data[n]['type_line'].split() for n in deck))]:
                comps[metric,count].update(n=1,w=int(g['outcome']=='win'))
            if arm!='alpha':
                incoming=arm.split(' / ')[0]
                for event in g['fetch']:
                    if event['card']==incoming:
                        usage[incoming,event['target'],event.get('turn') or 0]+=1
    with (folder/'composition.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['bracket','metric','count','n','wr'])
        for (metric,count),c in sorted(comps.items()):
            w.writerow(['B3',metric,count,c['n'],100*c['w']/c['n']])
    with (folder/'fetch_usage.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['incoming','target','own_turn','uses'])
        w.writerows((*k,v) for k,v in sorted(usage.items()))
    summary=json.loads((folder/'summary.json').read_text())
    summary['metric_schema']='natural-fetch-tutor-unmeasured-v1'
    summary['limitations']=['Pooled metrics mix arms; use paired deck differences for replacement comparisons.',
      'Tutor access was not collected. Limits excluded. No combined variant tested.']
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    p=folder/'overview.html'
    page=p.read_text().replace('<p><a href="report.html">','<p><a href="fetch_usage.csv">Fetch-Ziele und Zugnummern</a> · <a href="report.html">')
    page=page.replace('Die Fetch-Auswahl hängt vom Pilot ab.','Die Fetch-Auswahl hängt vom Pilot ab. Raugrin Triome wird häufig gesucht und kommt getappt ins Spiel. Die Zielwahl sollte bei einer Diagnose auf verfügbare ungetappte Alternativen geprüft werden.')
    p.write_text(page)
    print(dict(outcomes), 'incoming fetch activations',sum(usage.values()))

if __name__=='__main__':main()
