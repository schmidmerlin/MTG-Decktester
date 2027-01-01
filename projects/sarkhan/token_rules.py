"""Replacement of artifact-token creation by Draconic Visitor."""


def token_plan(requested, count, *, visitor_count):
    """Return the resulting token kind and count before tokens enter.

    The host retains instructions such as tapped, attacking and exile at end
    of combat. Apply the replacement once per creation event.
    """
    if count < 0 or visitor_count < 0:
        raise ValueError("Negative token count")
    if requested in {"Treasure", "Clue", "Food", "Blood", "Powerstone",
                     "Artifact copy"} and visitor_count:
        return "Dragon 5/5 flying", count
    return requested, count
