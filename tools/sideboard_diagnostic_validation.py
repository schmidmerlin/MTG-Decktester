"""Validate event-count diagnostic reports without claiming win-rate coverage."""
import csv
import hashlib
import json
from pathlib import Path


def validate_diagnostic(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'diagnostic_validation.json').read_text())
    summary = json.loads((folder / 'summary.json').read_text())
    selection = json.loads((folder / 'selection.json').read_text())
    with (folder / 'diagnostic_cards.csv').open(newline='') as f:
        cards = list(csv.DictReader(f))
    with (folder / 'games.csv').open(newline='') as f:
        games = list(csv.DictReader(f))
    if meta['kind'] != 'sideboard-behaviour-diagnostic' or len(cards) != meta['cards']:
        raise ValueError('Invalid diagnostic card count')
    if len({r['card'] for r in cards}) != len(cards) or len(games) != meta['games']:
        raise ValueError('Duplicate cards or invalid game count')
    if hashlib.sha256((folder / 'selection.json').read_bytes()).hexdigest() != summary['selection_sha256']:
        raise ValueError('Selection fingerprint mismatch')
    hashes = {v['sha256'] for v in selection}
    keys = {(g['bracket'], g['variant'], g['seed']) for g in games}
    if len(keys) != len(games) or any(g['variant'] not in hashes for g in games):
        raise ValueError('Invalid game identities')
    for bracket, data in summary['brackets'].items():
        actual = {}
        for g in games:
            if g['bracket'] == bracket:
                actual[g['outcome']] = actual.get(g['outcome'], 0) + 1
        if actual != data['outcomes']:
            raise ValueError('Outcome mismatch')
    return True
