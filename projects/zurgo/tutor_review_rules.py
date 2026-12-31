"""Scenario-aware tutor policy for the Zurgo tutor comparison."""
import csv
from functools import lru_cache
from pathlib import Path
from .gc_explore_rules import GcPilot
from .tutor_planning import TutorPlanning, PLANNED_TUTORS
from . import tutor_targets as targets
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


@lru_cache(maxsize=1)
def target_played_priors():
    # Frozen review snapshot used to select the current whitelist.
    with Path(__file__).with_name('tutor_target_review.csv').open() as f:
        return {r['card']: (int(r['played_wins']), int(r['played_n']))
                for r in csv.DictReader(f) if int(r['played_n']) >= 20}


def intent_data():
    return dict(name=INTENT, mana_cost='{1}{B}', cmc=2, type_line='Sorcery',
                oracle_text='As an additional cost to cast this spell, sacrifice a creature. Search your library for a card, put that card into your hand, then shuffle.',
                colors=['B'], color_identity=['B'], keywords=[], layout='normal')


class TutorPilot(TutorPlanning, GcPilot):
    def tutor_candidates(self, name):
        # Apply the strategic whitelist after the tutor's rules restrictions.
        return [key for key in super().tutor_candidates(name)
                if self.cards[key]['name'] in targets.TUTOR_TARGETS]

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
        """Score the next useful play using visible state, with WR as a tie-breaker."""
        name = self.cards[key]['name']
        if name not in targets.TUTOR_TARGETS:
            return -100
        ctx = self.tutor_context(tutor)
        board, hand, units = ctx['board'], ctx['hand'], ctx['units']
        count = len(units)
        small = sum(1 for u in units if u.power <= 2)
        zurgo = ctx['zurgo']
        # Current board is visible. Do not inspect library order or hidden hands.
        attack_power = sum(max(0, u.power) for u in units)
        wins, n = target_played_priors().get(name, (0, 0))
        # Conditional Played WR is a small, shrunk tie-breaker.
        score = 8 * ((wins + 20) / (n + 50) - .40)
        if name in hand or name in board:
            return score - 20
        if name == 'Arabella, Abandoned Doll':
            # Develop only when a proactive play is missing. Her attack
            # trigger scales with other small creatures already in play.
            has_development = bool((board | hand) & targets.PROACTIVE)
            score += (5 if count < 2 else 2) + min(3, small)
            if has_development:
                score -= 5
            if ctx['lands'] < 3 and ctx['budget'] < 2:
                score -= 3
        elif name == 'Battle Angels of Tyr':
            # A second threat with evasion is useful on a sparse board,
            # provided the next turn can support its four-mana cost.
            score += 4 if count < 2 else 1
            if (board | hand) & targets.PROACTIVE:
                score -= 3
        elif name in targets.FINISHERS:
            # Combat payoffs require an attack base. A single small creature
            # does not justify spending a tutor on an expensive finisher.
            score += -6 if count < 2 else min(7, count + attack_power // 3)
            if (board | hand) & targets.FINISHERS:
                score -= 4
            if name == 'Blade Historian' and count >= 3:
                score += 2
            if name in ('Aurelia, the Warleader', 'Karlach, Fury of Avernus') and count >= 2:
                score += 1
        elif name in targets.PROTECTION:
            # Reserve a shield for a valuable board with no protection
            # already held. Three expendable tokens alone do not justify it.
            valuable = sum(1 for u in units if u.commander or
                           (not u.token and self.value(u) >= 5))
            if not valuable or (board | hand) & targets.PROTECTION:
                score -= 5
            else:
                score += min(4, valuable * 2) + (1 if count >= 3 else 0)
            if name == 'Flawless Maneuver':
                score += 1 if zurgo else -2
            if name == 'Flare of Fortitude':
                # Free only if a non-token white creature can be sacrificed.
                white = [u for u in units if not u.token and 'white' in u.traits]
                score += 1 if any(not u.commander and self.value(u) < 5 for u in white) else -1
        elif name == 'Anguished Unmaking':
            # Removal should answer an actual significant legal permanent.
            threats = self.spell_candidates(name)
            threat = max((self.value(u) for u in threats), default=0)
            score += min(6, threat) - 4 if threat else -6
        elif name == 'Untimely Malfunction':
            # Artifact removal or a relevant combat opening needs a board.
            artifacts = [u for u in self.pieces() if self.owner(u) != 0
                         and 'artifact' in u.card_types and self.legal(u, 'destroy', 0)]
            blockers = [u for u in self.pieces() if self.owner(u) != 0 and u.kind == 'unit']
            score += min(5, max((self.value(u) for u in artifacts), default=0)) - 3 if artifacts else -3
            if count >= 2 and blockers:
                score += 1
        return score

    def allow_main_cast(self, name):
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

