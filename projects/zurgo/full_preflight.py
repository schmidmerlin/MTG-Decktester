"""Preflight for bounded diagnostics. Passing does not certify deck strength."""
import hashlib
import subprocess
import sys
from pathlib import Path
from .review_adapter import submitted
from .full_adapter import FullB3, FullB4

ROOT = Path(__file__).resolve().parents[2]
DECK_SHA256 = 'ae4916f2988a28b18c6134069de981cc547d8f210d5d9895f26886ce644033b8'


def run():
    deck = (ROOT / 'projects/zurgo/deck.txt').read_bytes()
    # The submitted list is immutable; the exploratory board may change.
    submitted_bytes = deck.split(b'[Testboard]', 1)[0] + b'[Testboard]\n\n[Excluded]\n'
    if hashlib.sha256(submitted_bytes).hexdigest() != DECK_SHA256:
        raise RuntimeError('Submitted deck changed')
    data, zones = submitted()
    names = zones['Commander'] + zones['Maindeck']
    if len(names) != 100 or any(n not in data for n in names):
        raise RuntimeError('Invalid submitted list')
    for cls in (FullB3, FullB4):
        if not callable(getattr(cls, 'own_turn', None)):
            raise RuntimeError('Missing pilot for ' + cls.__name__)
    commands = [
        ['-m', 'projects.zurgo.audit_review'],
        ['projects/zurgo/validate_deck.py'],
        ['-m', 'unittest', 'projects.zurgo.full_tests', 'projects.zurgo.integration_tests',
         'projects.zurgo.review_tests', 'projects.zurgo.resolution_tests', 'projects.zurgo.pilot_review_tests', '-q'],
        ['-m', 'unittest', 'discover', '-s', 'projects/zurgo/playable_tests', '-q'],
        ['-m', 'unittest', 'discover', '-s', 'baseline_v06/Lab', '-p', 'test_*.py', '-q'],
    ]
    import os
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    for args in commands:
        subprocess.run([sys.executable, *args], cwd=ROOT, env=env, check=True)


if __name__ == '__main__':
    run()
