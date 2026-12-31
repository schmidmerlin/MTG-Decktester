"""Land-test access metrics including successful fetches.

The Zurgo summarizer also counts tutor and fetch access in Drawn.
This helper keeps land-fetch augmentation idempotent.
"""

def include_fetches(summary, events, seat):
    """Return a copy with land access and play augmented by fetched lands."""
    result = dict(summary)
    drawn = set(summary.get('drawn', ()))
    played = set(summary.get('played', ()))
    early = set(summary.get('t4', ()))
    fetched, fetched_early, sources = set(), set(), set()
    pending_source = None
    for event in events:
        if event.get('event') == 'fetch' and isinstance(event.get('card'), str):
            pending_source = (event['card'].rsplit('#', 1)[0], event.get('target'))
        # Count the target only after it actually enters the battlefield.
        if event.get('event') != 'land' or not event.get('fetched'):
            continue
        card = event.get('card')
        if not isinstance(card, str):
            continue
        name = card.rsplit('#', 1)[0]
        if pending_source and pending_source[1] == card:
            sources.add(pending_source[0])
        pending_source = None
        fetched.add(name)
        rnd = event.get('round', 999)
        # Same own-turn cutoff as the standard Zurgo T4 summarizer.
        if rnd < 4 or (rnd == 4 and (event.get('active', 0) + seat) % 4 <= seat):
            fetched_early.add(name)
    result.update(
        drawn_natural=sorted(summary.get('drawn_natural', drawn)),
        played_direct_or_fetched=sorted(played | fetched | sources),
        fetch_sources=sorted(sources),
        fetched=sorted(fetched),
        fetched_t4=sorted(fetched_early),
        drawn=sorted(drawn | fetched),
        played=sorted(played | fetched | sources),
        t4=sorted(early | fetched_early),
    )
    return result
