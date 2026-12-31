"""Extend the finalist screening with the black universal tutors."""
from . import run_gc_finalists as base
from .gc_black_rules import BlackTutorPilot, imperial_data

def init():
    base.gc.init()
    base.gc.engine.DATA['Imperial Seal'] = imperial_data()
    import signal
    signal.signal(signal.SIGALRM, base.gc.engine.alarm)

if __name__ == '__main__':
    base.CANDIDATES = ['Demonic Tutor', 'Vampiric Tutor', 'Imperial Seal']
    base.TutorPilot = BlackTutorPilot
    base.init = init
    base.main()
