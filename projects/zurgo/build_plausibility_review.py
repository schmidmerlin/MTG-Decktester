"""Build qualitative reviews of the existing N300 data. Does not simulate."""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from render_report_shell import render_run

LABELS = {'H': 'High concern', 'M': 'Watch', 'L': 'No clear concern',
          'I': 'Insufficient direct evidence'}


def read_rows(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    notes = {}
    for line in (HERE / 'plausibility_notes.txt').read_text().splitlines():
        index, risk, reason = line.split('|', 2)
        if int(index) in notes or risk not in LABELS:
            raise ValueError(line)
        notes[int(index)] = (risk, reason)
    audit = {}
    for line in (HERE / 'plausibility_code_audit.txt').read_text().splitlines():
        index, status, finding = line.split('|', 2)
        if int(index) in audit or status not in ('D', 'P', 'V', 'U'):
            raise ValueError(line)
        audit[int(index)] = (status, finding)
    original = {b: read_rows(HERE / 'results' / ('n300-' + b.lower()) / 'cards.csv')
                for b in ('B3', 'B4')}
    assert len(notes) == len(audit) == len(original['B3']) == len(original['B4']) == 96
    assert [r['card'] for r in original['B3']] == [r['card'] for r in original['B4']]
    combined = []
    for i, (a, b) in enumerate(zip(original['B3'], original['B4'])):
        risk, reason = notes[i]
        status, finding = audit[i]
        item = dict(card=a['card'], category=a['category'], concern=LABELS[risk], reason=reason,
                    code_status=status, code_finding=finding)
        for bracket, row in [('b3', a), ('b4', b)]:
            for metric in ('overall', 'drawn', 'played', 't4'):
                for field in ('n', 'wins', 'wr', 'lo', 'hi'):
                    item[f'{bracket}_{metric}_{field}'] = row.get(f'{metric}_{field}', '')
        combined.append(item)
    out = HERE / 'results' / 'n300-plausibility'
    out.mkdir(parents=True, exist_ok=True)
    write_rows(out / 'combined.csv', combined)
    for bracket in ('B3', 'B4'):
        src = HERE / 'results' / ('n300-' + bracket.lower())
        dest = out / bracket.lower()
        dest.mkdir(exist_ok=True)
        for filename in ('summary.json', 'run.json', 'sources.csv', 'composition.csv', 'selection.json'):
            shutil.copyfile(src / filename, dest / filename)
        rows = []
        for i, row in enumerate(original[bracket]):
            risk, reason = notes[i]
            status, finding = audit[i]
            rows.append(dict(row, assessment=LABELS[risk], code_status=status,
                             code_finding=finding, reason=reason + ' | Code review: ' + finding))
        write_rows(dest / 'cards.csv', rows)
        summary = json.loads((dest / 'summary.json').read_text())
        summary['report_title'] = 'Zurgo · ' + bracket + ' · Plausibility review'
        summary['description'] += (' Qualitative review of all 96 cards. High concern means a plausible '
            'pilot or implementation bottleneck worth checking, not proof of weak card performance. '
            'Watch means a narrower question. Insufficient direct evidence is used for lands. '
            'The same deck-role assessment is shown in both brackets. Each reason includes a code review. '
            'Focused probes reproduced gaps for Caesar, Skullclamp and Firebender.')
        (dest / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
        (dest / 'analysis.md').write_text(
            '# Plausibility review · ' + bracket + '\n\n'
            'All 96 cards are reviewed. High concern prioritizes checking execution, not cutting cards. '
            'The same qualitative assessment is shown for both brackets. '
            'Access includes tutor access and opening hands. Played includes casts and land events; '
            'fetches can be absent while their targets are recorded. Commander is not drawn. '
            'T4 is access by turn 4. WRs are conditional associations, with overlapping samples. '
            'The deck baseline is overall WR in the report. Brackets have different opponents. '
            'Low counts and many comparisons make chance findings likely. '
            'Code status D in the CSV means a reproduced gap, P a partial or unresolved path, '
            'V a reviewed path without a specific issue, and U insufficient direct evidence. '
            'The reason column describes the specific finding. No new games were run.\n')
        page = render_run(dest, bracket)
        (dest / 'report.html').write_text(page)


if __name__ == '__main__':
    main()
