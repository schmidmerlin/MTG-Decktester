"""Reproducible exploratory variants. No game runs are started here."""
import hashlib
import json
import random

from .sideboard_preflight import load_pool, require_ready


def make_variant(seed, swaps=6, *, require_verified=True):
    zones, board, _, _ = load_pool()
    main = zones['Maindeck']
    if not 1 <= swaps <= min(len(main), len(board)):
        raise ValueError('Invalid swap count')
    rng = random.Random(seed)
    # Sample slots so basic lands can occur more than once.
    outgoing = sorted(rng.sample(range(len(main)), swaps))
    incoming = rng.sample(board, swaps)
    if require_verified:
        require_ready(incoming)
    variant = list(main)
    for index, name in zip(outgoing, incoming):
        variant[index] = name
    digest = hashlib.sha256(json.dumps(variant, ensure_ascii=False).encode()).hexdigest()
    return {
        'seed': seed, 'swaps': swaps, 'commander': zones['Commander'][0],
        'out_indices': outgoing, 'out': [main[i] for i in outgoing],
        'in': incoming, 'maindeck': variant, 'sha256': digest,
    }
