"""Imperial Seal uses the existing scenario-aware tutor policy."""
from .tutor_review_rules import TutorPilot
from .sideboard_rules import BOARD_SPELLS
from .integration_spells import SPELLS

IMPERIAL = 'Imperial Seal'
BOARD_SPELLS.add(IMPERIAL)
SPELLS.add(IMPERIAL)


def imperial_data():
    return dict(name=IMPERIAL, mana_cost='{B}', cmc=1.0, type_line='Sorcery',
                oracle_text='Search your library for a card, then shuffle and put that card on top. You lose 2 life.',
                colors=['B'], color_identity=['B'], keywords=[], layout='normal',
                scryfall_uri='https://scryfall.com/card/2x2/79/imperial-seal')


class BlackTutorPilot(TutorPilot):
    def allow_main_cast(self, name):
        if name == IMPERIAL:
            return bool(self.tutor_candidates(name)) and (not self.hand or self.players[0].mana >= 3)
        return super().allow_main_cast(name)

    def tutor_score(self, key, tutor):
        return super().tutor_score(key, 'Vampiric Tutor' if tutor == IMPERIAL else tutor)

    def resolve_spell(self, name, target=None, **kwargs):
        if name != IMPERIAL:
            return super().resolve_spell(name, target, **kwargs)
        # Use the same target policy as the other top-deck tutor.
        chosen = self.tutor_choice(IMPERIAL)
        if chosen:
            self.library.remove(chosen)
            self.r.shuffle(self.library)
            self.library.append(chosen)
            self.note('search', source=IMPERIAL, card=chosen)
        self.change_life(0, -2)
