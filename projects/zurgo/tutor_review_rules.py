"""Scenario-aware tutor policy for the Zurgo tutor comparison."""
import csv
from functools import lru_cache
from pathlib import Path
from .gc_explore_rules import GcPilot
from .sideboard_rules import BOARD_SPELLS
from .integration_spells import SPELLS

INTENT = 'Diabolic Intent'
TUTORS = ('Vampiric Tutor', 'Demonic Tutor', INTENT, 'Enlightened Tutor', 'Gamble')
# The shared spell dispatcher also handles the additional-cost spell.
BOARD_SPELLS.add(INTENT)
SPELLS.add(INTENT)
BASELINE = Path(__file__).parent / 'results/2026-12-31-b4-seven-randomswap/baseline-cards.csv'


@lru_cache(maxsize=1)
def priors():
    with BASELINE.open() as f:
        return {r['card']: (int(r['drawn_wins']), int(r['drawn_n']))
                for r in csv.DictReader(f) if r['origin'] == 'Main' and r['drawn_n']}


def intent_data():
    return dict(name=INTENT, mana_cost='{1}{B}', cmc=2, type_line='Sorcery',
                oracle_text='As an additional cost to cast this spell, sacrifice a creature. Search your library for a card, put that card into your hand, then shuffle.',
                colors=['B'], color_identity=['B'], keywords=[], layout='normal')


class TutorPilot(GcPilot):
    def prepare_sideboard(self, data, names):
        super().prepare_sideboard(data, names)
        self.tutor_priors = priors()

    def tutor_score(self, key, tutor):
        name = self.cards[key]['name']
        board = self.pieces(0)
        present = {self.name(x) for x in board}
        hand = {self.cards[k]['name'] for k in self.hand}
        units = self.units(0)
        tokens = sum(bool(x.token) for x in units)
        lands = len(self.lands())
        # Shrink the observed drawn WR toward the baseline 24% to limit noise.
        wins, n = self.tutor_priors.get(name, (0, 0))
        rate = (wins + 20 * .24) / (n + 20)
        score = 12 * (rate - .24)
        if name in hand or name in present:
            score -= 10
        if self.cards[key]['kind'] == 'land':
            return score + (7 if lands < 3 and not any(
                self.cards[k]['kind'] == 'land' for k in self.hand) else -6) - (
                4 if tutor in ('Vampiric Tutor', 'Enlightened Tutor') else 0)
        top = tutor in ('Vampiric Tutor', 'Enlightened Tutor')
        affordable = self.tutor_affordable(name)
        if not top:
            score += 2 if affordable else -1
        if self.cards[key]['cost'] > max(lands + 1, self.players[0].mana + 1):
            score -= 3
        ramp = {'Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
                'Talisman of Hierarchy', "Jeska's Will"}
        combat = {'Karlach, Fury of Avernus', 'Ainok Strike Leader', 'Voice of Victory',
                  'Hero of Bladehold', 'Delney, Streetwise Lookout', 'Blade Historian',
                  'Isshin, Two Heavens as One', 'Mondrak, Glory Dominus'}
        death = {'Blood Artist', 'Elas il-Kor, Sadistic Pilgrim', 'Marionette Apprentice'}
        protection = {"Teferi's Protection", 'Flawless Maneuver', 'Flare of Fortitude',
                      'Deflecting Swat', "Dawn's Truce"}
        interaction = {'Swords to Plowshares', 'Anguished Unmaking', 'Dire Tactics',
                       'Untimely Malfunction'}
        if name in ramp:
            score += 5 if lands < 4 and not present & ramp and not hand & ramp else 0
        if name in combat:
            score += min(4, len(units)) if len(units) >= 2 else 1
        if name in death:
            score += min(4, tokens + len(units) // 2) + (2 if not present & death else 0)
        if name in protection:
            score += min(6, len(units)) if len(units) >= 3 else -3
        if name in interaction:
            targets = self.spell_candidates(name)
            score += 3 if targets else -2
        # Clamp remains usable with tokens, but is a low-performing default target.
        if name == 'Skullclamp':
            score += min(2, tokens) - 4
        if name in ('Demonic Tutor', 'Vampiric Tutor', INTENT, 'Gamble', 'Enlightened Tutor'):
            score -= 5
        return score

    def allow_main_cast(self, name):
        if name == INTENT:
            return bool(self.units(0)) and bool(self.tutor_candidates(name))
        if name in TUTORS:
            return bool(self.tutor_candidates(name)) and (
                name not in ('Vampiric Tutor', 'Enlightened Tutor') or self.players[0].mana >= 2)
        return super().allow_main_cast(name)

    def choose_spell_target(self, name):
        if name == INTENT:
            return True if self.tutor_candidates(name) else None
        return super().choose_spell_target(name)

    def pay_spell(self, name, cost, why, x=0):
        if name != INTENT:
            return super().pay_spell(name, cost, why, x)
        victims = sorted(self.units(0), key=self.sacrifice_cost_score)
        if not victims or self.mana_plan(cost) is None:
            return False
        if not super().pay_spell(name, cost, why, x):
            return False
        return self.sacrifice_for_cost(victims[0], name)

    def tutor_choice(self, name):
        # Reuse identical mana checks only during this decision.
        self._tutor_mana = {}
        try:
            return super().tutor_choice(name)
        finally:
            self._tutor_mana = None

    def tutor_affordable(self, name):
        cost = self.card_cost(name)
        cache = getattr(self, '_tutor_mana', None)
        if cache is None:
            return self.mana_plan(cost) is not None
        if cost not in cache:
            cache[cost] = self.mana_plan(cost) is not None
        return cache[cost]

