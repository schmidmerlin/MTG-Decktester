"""Land-test access metrics including successful fetches.

Only land tests use this convention. The ordinary deck metrics retain their
natural-draw and actual-play definitions.
"""

def include_fetches(summary, events, seat):
    """Return a copy with land access and play augmented by fetched lands."""
    result = dict(summary)
    drawn = set(summary.get('drawn', ()))
    played = set(summary.get('played', ()))
    early = set(summary.get('t4', ()))
    fetched, fetched_early = set(), set()
    for event in events:
        # Count the target only after it actually enters the battlefield.
        if event.get('event') != 'land' or not event.get('fetched'):
            continue
        card = event.get('card')
        if not isinstance(card, str):
            continue
        name = card.rsplit('#', 1)[0]
        fetched.add(name)
        rnd = event.get('round', 999)
        # Same own-turn cutoff as the standard Zurgo T4 summarizer.
        if rnd < 4 or (rnd == 4 and (event.get('active', 0) + seat) % 4 <= seat):
            fetched_early.add(name)
    result.update(
        drawn_natural=sorted(drawn),
        played_direct_or_fetched=sorted(played | fetched),
        fetched=sorted(fetched),
        fetched_t4=sorted(fetched_early),
        drawn=sorted(drawn | fetched),
        played=sorted(played | fetched),
        t4=sorted(early | fetched_early),
    )
    return result
