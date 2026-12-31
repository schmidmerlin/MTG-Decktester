"""Scenario-aware tutor policy for the Zurgo tutor comparison."""
import csv
from functools import lru_cache
from pathlib import Path
from .gc_explore_rules import GcPilot
from .tutor_planning import TutorPlanning, PLANNED_TUTORS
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


@lru_cache(maxsize=1)
def played_priors():
    path = BASELINE.parent / 'cards.csv'
    with path.open() as f:
        return {r['card']: (int(r['played_wins']), int(r['played_n']))
                for r in csv.DictReader(f) if r['played_n'] and int(r['played_n']) >= 20}


def intent_data():
    return dict(name=INTENT, mana_cost='{1}{B}', cmc=2, type_line='Sorcery',
                oracle_text='As an additional cost to cast this spell, sacrifice a creature. Search your library for a card, put that card into your hand, then shuffle.',
                colors=['B'], color_identity=['B'], keywords=[], layout='normal')


class TutorPilot(TutorPlanning, GcPilot):
    def prepare_sideboard(self, data, names):
        super().prepare_sideboard(data, names)
        self.tutor_priors = priors()

    def tutor_context(self, tutor):
        units = self.units(0)
        board = {self.name(x) for x in self.pieces(0)}
        hand = {self.cards[k]['name'] for k in self.hand}
        tokens = sum(bool(x.token) for x in units)
        zurgo = any(x.commander for x in units)
        # During target preview the tutor is still in hand. At resolution
        # its mana has already been paid and it is on the stack.
        budget = self.players[0].mana
        if tutor in hand:
            budget = max(0, budget - int(self.carddata[tutor].get('cmc', 0)))
        return dict(units=units, board=board, hand=hand, tokens=tokens,
                    zurgo=zurgo, lands=len(self.lands()), budget=budget)

    def tutor_score(self, key, tutor):
        name = self.cards[key]['name']
        ctx = self.tutor_context(tutor)
        board, hand, units = ctx['board'], ctx['hand'], ctx['units']
        tokens, lands, budget = ctx['tokens'], ctx['lands'], ctx['budget']
        top = tutor in ('Vampiric Tutor', 'Enlightened Tutor')
        # Played WR is conditional on deployment. Shrink it and keep it a
        # secondary signal behind immediate legal and strategic needs.
        wins, n = played_priors().get(name, (0, 0))
        rate = (wins + 50 * .40) / (n + 50)
        score = 12 * (rate - .40)
        if name in hand or name in board:
            score -= 12
        if self.cards[key]['kind'] == 'land':
            missing_land = not any(self.cards[k]['kind'] == 'land' for k in self.hand)
            return score + (7 if lands < 3 and missing_land else -7) - (4 if top else 0)

        cost = self.cards[key]['cost']
        free = name == 'Flawless Maneuver' and ctx['zurgo']
        affordable = free or self.tutor_affordable(name)
        if not top:
            score += 2 if affordable and (free or cost <= budget) else -3
        elif cost > max(lands + 1, budget):
            score -= 3
        # A topdeck usually needs another draw and is less useful for an
        # immediate response. Never assume the library's unknown next card.
        if top:
            score -= 1

        finishers = {'Aurelia, the Warleader', 'Blade Historian',
                     'Karlach, Fury of Avernus'}
        proactive = {'Adeline, Resplendent Cathar', "Caesar, Legion's Emperor",
                     'Anim Pakal, Thousandth Moon', 'Ainok Strike Leader',
                     'Hero of Bladehold', 'Battle Angels of Tyr', 'Voice of Victory'}
        tokens_engines = proactive | {'Zurgo Stormrender', 'General Kreat, the Boltbringer',
                         'Stadium Headliner', 'Ocelot Pride'}
        outlets = {'Viscera Seer', 'Phyrexian Altar', "Ashnod's Altar",
                   'Warren Soultrader', 'Goblin Bombardment', 'Phyrexian Tower'}
        protection = {'Flawless Maneuver', "Teferi's Protection", 'Flare of Fortitude',
                      "Dawn's Truce", 'Deflecting Swat'}
        ramp = {'Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
                'Talisman of Hierarchy', "Jeska's Will"}
        death = {'Blood Artist', 'Elas il-Kor, Sadistic Pilgrim', 'Marionette Apprentice'}
        interaction = {'Swords to Plowshares', 'Anguished Unmaking', 'Dire Tactics',
                       'Untimely Malfunction'}
        # Count pieces already available in hand or on the battlefield.
        available = board | hand
        board_engines = board & tokens_engines
        hand_engines = hand & tokens_engines
        # Infer the next useful play from visible resources and cards in hand.
        # Prefer a complementary piece when the intended play is already held.
        playable_hand = {self.cards[k]['name'] for k in self.hand
                         if self.cards[k]['kind'] != 'land'
                         and self.cards[k]['name'] not in TUTORS
                         and self.cards[k]['cost'] <= budget}
        if lands < 3 and not any(self.cards[k]['kind'] == 'land' for k in self.hand):
            goal = 'mana'
        elif ctx['zurgo'] and (tokens or board_engines) and not available & outlets:
            goal = 'sac_draw'
        elif len(units) >= 3 and not available & protection:
            goal = 'protect'
        elif len(units) >= 2 and (board_engines or playable_hand & proactive):
            goal = 'finish'
        else:
            goal = 'develop'
        goal_roles = {'mana': ramp, 'sac_draw': outlets, 'protect': protection,
                      'finish': finishers, 'develop': proactive}
        if name in goal_roles[goal]:
            score += 3
        # If the hand already executes this goal, favour a complementary card.
        if playable_hand & goal_roles[goal] and name in goal_roles[goal]:
            score -= 4
        if goal == 'develop' and name in finishers and len(units) < 2:
            score -= 2
        if goal == 'finish' and name in proactive:
            score -= 2
        if name in finishers:
            score += min(6, len(units) + tokens) if len(units) >= 2 else -1
            if available & finishers:
                score -= 3
        if name in proactive:
            score += 5 if not board_engines and not hand_engines else 1
            if len(units) < 2:
                score += 2
        if name in ramp:
            score += 5 if lands < 4 and not available & ramp else -1
        if name in outlets:
            # Zurgo draws only when an attacking token leaves. An outlet
            # enables that timing when an attack/token source is available.
            engine_ready = tokens > 0 or bool(board_engines)
            if not available & outlets and ctx['zurgo'] and engine_ready:
                score += 6
            elif not available & outlets and (engine_ready or hand_engines):
                score += 2
            else:
                score -= 2
        if name in death:
            score += min(4, tokens + len(units) // 2)
            score += 2 if not available & death else -2
        if name in protection:
            wide = len(units) >= 3
            score += (min(6, len(units)) + (2 if ctx['zurgo'] else 0)) if wide else -3
            if available & protection:
                score -= 3
            if name == 'Flawless Maneuver' and ctx['zurgo']:
                score += 2
            if name == "Teferi's Protection" and not wide:
                score -= 1
            if top:
                score -= 2
        if name in interaction:
            score += 3 if self.spell_candidates(name) else -3
            if available & interaction:
                score -= 2
        if name == 'Skullclamp':
            score += min(2, tokens) - 4
        if name in TUTORS:
            score -= 5
        return score

    def allow_main_cast(self, name):
        if name == INTENT:
            return bool(self.units(0)) and bool(self.tutor_candidates(name))
        if name in PLANNED_TUTORS:
            return self.should_tutor(name)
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
            plan = self.planned_tutor(name)
            if not plan:
                return None
            key = plan['target']
            if self.tutor_is_on_stack(name):
                self.planned_tutor_target = key
            self.note('tutor_decision', source=name, card=key, score=plan['value'],
                      horizon=plan['horizon'])
            return key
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

