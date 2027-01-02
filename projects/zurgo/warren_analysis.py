"""Summarise observational Warren traces without changing pilot policy."""
from collections import Counter
import gzip
import html
import json
import math
from pathlib import Path

WARREN = 'Warren Soultrader'


def interval(w, n):
    if not n:
        return None
    z = 1.96
    p = w / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [round(100*(c-h), 2), round(100*(c+h), 2)]


def stats(games):
    n = len(games)
    wins = sum(g['outcome'] == 'win' for g in games)
    return dict(wins=wins, games=n, wr=round(100*wins/n, 2) if n else None,
                wilson_95=interval(wins, n))


def first(game, event):
    return next((e for e in game['trace'] if e['event'] == event), None)


def analyze(folder: Path):
    with gzip.open(folder/'games.jsonl.gz', 'rt', encoding='utf8') as f:
        raw = [json.loads(line) for line in f]
    games = [g for g in raw if g['outcome'] in ('win', 'loss', 'draw')]
    groups = {}
    for event in ('warren_cast', 'warren_entered'):
        groups[event] = {}
        for label, test in [('1–4', lambda e: e['round'] <= 4),
                            ('5–6', lambda e: 5 <= e['round'] <= 6),
                            ('7+', lambda e: e['round'] >= 7)]:
            groups[event][label] = stats([g for g in games if (e := first(g, event)) and test(e)])
    entered = [g for g in games if g['entry_seen']]
    groups['zurgo_at_entry'] = {
        str(flag): stats([g for g in entered if first(g, 'warren_entered')['context']['zurgo'] == flag])
        for flag in (True, False)}
    def sac(g, attacking=False):
        return any(e['event'] == 'sacrifice_choice' and e['outlet'] == WARREN and
                   (not attacking or (e['token'] and e['attacking'] and e['context']['zurgo']))
                   for e in g['trace'])
    groups['warren_sacrifice'] = {
        'any': stats([g for g in entered if sac(g)]),
        'none': stats([g for g in entered if not sac(g)]),
        'attacking_token_with_zurgo': stats([g for g in entered if sac(g, True)])}
    groups['drawn'] = stats([g for g in games if WARREN in g['drawn']])
    groups['entered'] = stats(entered)
    groups['overall'] = stats(games)
    events = [e for g in games for e in g['trace']]
    sacrifices = Counter((e['token'], e['attacking'], e['context']['zurgo'])
                         for e in events if e['event'] == 'sacrifice_choice' and e['outlet'] == WARREN)
    departures = Counter((e['attacking'], e['zurgo'], e['delayed']) for e in events
                         if e['event'] == 'token_departure' and e['cause'] == WARREN)
    windows = Counter()
    for g in games:
        trace = g['trace']
        for i, e in enumerate(trace):
            if e['event'] != 'end_combat_window':
                continue
            windows['windows'] += 1
            for uid in e['eligible']:
                windows['eligible_tokens'] += 1
                departure = next((d for d in trace[i+1:] if d['event'] == 'token_departure'
                                  and d['uid'] == uid), None)
                windows['next_departure:' + str((departure or {}).get('cause', 'none'))] += 1
    summary = dict(groups=groups,
        sacrifice_choices=[dict(token=k[0], attacking=k[1], zurgo=k[2], count=v)
                           for k, v in sacrifices.items()],
        token_departures=[dict(attacking=k[0], zurgo=k[1], delayed=k[2], count=v)
                          for k, v in departures.items()],
        end_combat_observations=dict(windows),
        caveats=['Observational groups are not randomized. Later casts require surviving longer.',
                 'A token departure can queue a trigger that may not resolve before game end.',
                 'Window counts may repeat tokens and do not prove an alternative play was superior.',
                 'Logs start at entry, with earlier Warren access and main choices retained.'])
    (folder/'warren_analysis.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    lines = ['# Warren Soultrader · B4 N1000', '',
             'Unchanged Zurgo list. Timing is the first cast or first battlefield entry per game.', '',
             '| Group | Wins / games | WR | 95% Wilson interval |',
             '|---|---:|---:|---:|']
    for group, values in groups.items():
        if 'wins' in values:
            values = {'all': values}
        for label, s in values.items():
            ci = s['wilson_95']
            lines.append(f"| {group} · {label} | {s['wins']}/{s['games']} | {s['wr']}% | {ci[0]}–{ci[1]}% |" if ci else f'| {group} · {label} | 0/0 | — | — |')
    lines += ['', '## Sacrifice and interaction observations', '',
              json.dumps(dict(sacrifice_choices=summary['sacrifice_choices'],
              token_departures=summary['token_departures'], end_combat_observations=dict(windows)),
              ensure_ascii=False, indent=2), '', *summary['caveats']]
    md = '\n'.join(lines)+'\n'
    (folder/'warren_analysis.md').write_text(md)
    (folder/'warren_analysis.html').write_text(
        '<!doctype html><meta charset="utf-8"><title>Warren N1000</title>'
        '<style>body{max-width:980px;margin:3rem auto;font:16px system-ui;padding:0 1rem}'
        'pre{white-space:pre-wrap;background:#f4f5f6;padding:1rem}</style>'
        '<h1>Warren Soultrader · B4 N1000</h1><p><a href="report.html">Full deck report</a></p>'
        '<pre>'+html.escape(md)+'</pre>')
    return summary
