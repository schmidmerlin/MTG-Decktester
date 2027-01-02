"""Experimental Zurgo-only Warren timing policy. Default pilot is unchanged."""
from collections import Counter
from .tutor_review_rules import TutorPilot

WARREN = 'Warren Soultrader'


class WarrenTimingPilot(TutorPilot):
    def __init__(self, *args, **kwargs):
        self.warren_metrics = Counter()
        self.warren_refund_requested = False
        super().__init__(*args, **kwargs)

    def refund_victims(self):
        # Only small, nonattacking creature tokens are expendable for this test.
        if self.life_locked() or self.players[0].life < 7:
            return []
        return sorted((u for u in self.units(0) if u.token and not u.commander
                       and u.uid not in self.attacking and not u.phased
                       and u.power <= 2 and u.tough <= 2),
                      key=lambda u: (self.sacrifice_cost_score(u), u.uid))

    def filter_main_options(self, options):
        self.warren_refund_requested = False
        warren = [o for o in options if self.cards[o[1]]['name'] == WARREN]
        others = [o for o in options if self.cards[o[1]]['name'] != WARREN]
        if not warren:
            return options
        if not others:
            self.warren_metrics['only_play_windows'] += 1
            return options
        if len(self.refund_victims()) >= 3:
            self.warren_refund_requested = True
            self.warren_metrics['refund_eligible_windows'] += 1
            return options
        self.warren_metrics['deferred_windows'] += 1
        return others

    def cast_action(self, key, **kwargs):
        is_warren = self.cards[key]['name'] == WARREN
        refund = is_warren and self.warren_refund_requested
        self.warren_refund_requested = False
        result = super().cast_action(key, **kwargs)
        if not is_warren:
            return result
        self.warren_metrics['cast_attempts'] += 1
        source = next(iter(self.permanents_named(WARREN)), None)
        if not result or source is None:
            return result
        self.warren_metrics['resolved'] += 1
        if refund:
            victims = self.refund_victims()
            if len(victims) < 3:
                self.warren_metrics['refund_unavailable_after_resolution'] += 1
                return result
            paid = 0
            for victim in victims[:3]:
                if self.owner(source) != 0 or self.owner(victim) != 0:
                    break
                if not self.sacrifice(source, victim):
                    break
                paid += 1
            self.warren_metrics['refund_tokens_sacrificed'] += paid
            self.warren_metrics['full_refunds'] += int(paid == 3)
        return result
