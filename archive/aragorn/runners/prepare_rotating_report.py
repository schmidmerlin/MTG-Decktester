"""Package a completed rotating run without publishing raw game logs on Pages."""
import argparse,csv,gzip,html,json,shutil
from collections import Counter
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    for n in ('run','fixed','dest','pages'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    cfg=json.loads((a.run/'run.json').read_text())
    if cfg['status']!='finished':raise ValueError('Run is incomplete')
    dest=a.dest;pages=a.pages
    dest.mkdir(parents=True,exist_ok=False);pages.mkdir(parents=True,exist_ok=False)
    for f in (a.run/'report').iterdir():
        if f.is_file():shutil.copy2(f,dest/f.name)
    for n in ('run.json','selection.json'):shutil.copy2(a.run/n,dest/n)
    shutil.copytree(a.run/'comparison',dest/'comparison')
    summary=json.loads((dest/'comparison/summary.json').read_text())
    robust=json.loads((dest/'comparison/robustness.json').read_text())
    def exposure(run):
        variants={v['id']:v for v in json.loads((run/'selection.json').read_text())}
        absent=Counter();wins=Counter()
        with (run/'games.jsonl').open() as f:
            for l in f:
                g=json.loads(l)
                if g['outcome'] not in ('win','loss','draw'):continue
                for n in variants[g['variant']]['removed']:
                    absent[n]+=1;wins[n]+=g['outcome']=='win'
        return absent,wins
    from run_current import zones
    ac,aw=exposure(a.run);fc,fw=exposure(a.fixed)
    with (dest/'comparison/mainboard_absence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['card','rotating_absent_n','rotating_absent_wins','fixed_absent_n','fixed_absent_wins'])
        for n in zones['Maindeck']:w.writerow([n,ac[n],aw[n],fc[n],fw[n]])
    metrics=robust['metrics'];esc=html.escape
    table='<table id="robust"><thead><tr><th>Metric</th><th>Rotating median rho</th><th>Fixed median rho</th><th>Median difference</th></tr></thead><tbody>'
    for m,values in metrics.items():
        table+='<tr>'+''.join('<td>'+esc(str(x))+'</td>' for x in [m,*[round(values[k]['median'],3) for k in ('adaptive_vs_holdout','fixed_matched_vs_holdout','difference')]])+'</tr>'
    table+='</tbody></table>'
    section='<h2>Equal-budget comparison</h2><p>Testboard only. Median Spearman correlation with an independent fixed holdout across 30 balanced fixed subsamples. The holdouts overlap across repetitions and are not ground truth. Higher is better.</p>'+table
    section+='<p><a href="comparison/robustness.json">Sensitivity results</a> · <a href="comparison/mainboard_absence.csv">Mainboard removal exposure</a> · <a href="comparison/cards_comparison.csv">Per-card comparison</a></p>'
    section+='<p>Some mainboard cards have little or no removal exposure. The rotating method improves testboard coverage, but individual replacement effects remain uncertain. In-flight games can exceed four draws per visit.</p>'
    section+='<script>document.querySelectorAll("#robust th").forEach((h,i)=>{let asc=true;h.style.cursor="pointer";h.onclick=()=>{let t=document.querySelector("#robust tbody"),a=[...t.rows];a.sort((x,y)=>{let p=x.cells[i].innerText,q=y.cells[i].innerText;return (Number.isFinite(+p)&&Number.isFinite(+q)?p-q:p.localeCompare(q))*(asc?1:-1)});a.forEach(r=>t.append(r));asc=!asc}})</script>'
    page=(dest/'report.html').read_text().replace('</body>',section+'</body>')
    (dest/'report.html').write_text(page)
    (dest/'README.md').write_text(
      '# Rotating B4 exploratory swaps\n\n'
      f"{cfg['games_completed']} attempts, {cfg['outcomes']}. "
      f"{summary['adaptive_coverage']}/{summary['pool_size']} testboard cards meet the targets.\n\n"
      'Four natural draws per visit trigger rotation. Results accumulate across visits. '
      'Eight active swaps at most, fixed land count, up to eight games in flight. '
      'Only observations drive the sampler. Each visit can exceed four draws.\n\n'
      'See comparison/ for equal-budget holdout agreement and mainboard removal exposure. '
      'The holdout is not ground truth. The previous fixed cohort remains unchanged. '
      'No card changes are approved. Full raw records are in raw/*.jsonl.gz.\n')
    public=['report.html','cards.csv','sources.csv','composition.csv','summary.json','run.json',
            'selection.json']
    for n in public:shutil.copy2(dest/n,pages/n)
    shutil.copytree(dest/'comparison',pages/'comparison')
    raw=dest/'raw';raw.mkdir()
    with (a.run/'games.jsonl').open('rb') as f:
        part=0
        while True:
            lines=[f.readline() for _ in range(4800)];lines=[x for x in lines if x]
            if not lines:break
            with gzip.open(raw/f'games-{part:02d}.jsonl.gz','wb',compresslevel=6) as z:z.writelines(lines)
            part+=1

if __name__=='__main__':main()
