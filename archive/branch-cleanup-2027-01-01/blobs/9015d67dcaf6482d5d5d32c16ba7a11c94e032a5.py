"""Siegebreaker/Zurgo batch resolution, including state-based legend rule."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CopyBatch:
    created: int
    departed: int
    cards: int
    opponent_life_loss: int
    survivors: int


def resolve_zurgo_batch(opponents, *, existing=0, original_present=False,
                        token_doublers=0, attacking=True):
    """Resolve one creation event with all Zurgo copies entering simultaneously.

    Existing copies are also legendary Zurgos. Each sees every simultaneous
    token departure using the battlefield immediately before the SBA.
    The original, if present, is a nontoken. All objects share a name.
    """
    if min(opponents, existing, token_doublers) < 0:
        raise ValueError("Negative count")
    created = opponents * 2 ** token_doublers
    if not created:
        return CopyBatch(0, 0, 0, 0, existing + int(original_present))
    total = existing + created + int(original_present)
    departed_tokens = existing + created - (0 if original_present else 1)
    triggers = total * departed_tokens
    return CopyBatch(created, departed_tokens, triggers if attacking else 0,
                     0 if attacking else triggers, 1)
