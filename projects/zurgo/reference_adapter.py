"""Implement this adapter using the existing Python engine before execution.

prepare must verify the selected deck is actually loaded by the game loop.
task receives (bracket, variant, game_index) and returns a result with outcome
win, loss, draw, limit or error. See projects/aragorn/reference_adapter.py.
"""


def prepare(root, zones):
    raise NotImplementedError("Connect this deck to the existing game loop and validate it")


def task(job):
    raise NotImplementedError("No playable adapter installed")
