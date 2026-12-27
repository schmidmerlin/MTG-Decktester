"""Shared entry conditions for multiplayer lands used by the pilot."""
from functools import wraps

TWO_OPPONENT_LANDS = frozenset({
    "Bountiful Promenade", "Morphic Pool", "Luxury Suite", "Rejuvenating Springs",
    "Sea of Clouds", "Spectator Seating", "Spire Garden", "Training Center",
    "Undergrowth Stadium", "Vault of Champions",
})


def install(hero):
    previous = hero.playland
    if getattr(previous, "_multiplayer_land_rule", False):
        return

    @wraps(previous)
    def playland(game, name):
        result = previous(game, name)
        if name in TWO_OPPONENT_LANDS and len(game.live()) < 2:
            game.board[-1]["tap"] = True
        return result

    playland._multiplayer_land_rule = True
    hero.playland = playland
