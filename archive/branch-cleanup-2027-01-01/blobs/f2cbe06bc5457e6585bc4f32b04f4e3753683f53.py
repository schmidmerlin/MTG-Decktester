"""Incremental driver for deterministic, unopposed integration scenarios.

The full table driver remains disabled until response windows and the complete
card pool are supported.
"""
import re
from engine_support import land_game_class
from token_events import ZurgoEvents
from attack_events import ZurgoAttacks
from policy import SUPPORTED, candidates


def game_class():
    class ZurgoGame(ZurgoAttacks, ZurgoEvents, land_game_class()):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.drops = set()
            self.belladonna_resolved = 0
        def cost_for(self, n, x=0):
            from common import cost
            symbols = re.findall(r'\{([^}]+)\}', cost(n))
            generic = sum(int(s) for s in symbols if s.isdigit()) + symbols.count('X') * x
            cols = [s for s in symbols if s in set('WUBRGC')]
            hybrid = [s for s in symbols if '/' in s]
            if n == 'Zurgo Stormrender':
                generic += 2 * self.cmdcasts
            return generic, cols, hybrid

        def sources(self, casting):
            rocks = {'Sol Ring': ('CC',), 'Arcane Signet': tuple('WBR'),
                     'Talisman of Conviction': tuple('CRW'),
                     'Talisman of Hierarchy': tuple('CWB')}
            sources = [s for s in super().sources(casting)
                       if s[0] is None or s[0]['n'] not in rocks]
            for p in self.board:
                if p['n'] in rocks and not p['tap']:
                    sources.append((p, rocks[p['n']], ''))
            return sources

        def pay(self, plan):
            sources, used = plan[:2]
            pain = 0
            for i, out in used.items():
                p = sources[i][0]
                if not p:
                    continue
                name = p['n']
                if name == 'City of Brass':
                    pain += 1
                elif name == 'Mana Confluence':
                    pain += 1
                elif name in ('Talisman of Conviction', 'Talisman of Hierarchy',
                              'Battlefield Forge', 'Caves of Koilos'):
                    pain += int(any(c in out for c in 'WBR'))
            super().pay(plan)
            self.life -= pain

        def playland(self, n):
            super().playland(n)
            if n == 'Shadowy Backstreet' and self.lib:
                # Surveil the visible top card when the land actually enters.
                top = self.lib[-1]
                if self.bottom_score(top) < 2:
                    self.grave.append(self.lib.pop())

        def activate_land(self, permanent, ability, target=None):
            if permanent not in self.board:
                raise ValueError('Land is not on battlefield')
            n = permanent['n']
            if n == 'Minas Tirith' and ability == 'draw':
                if permanent['tap'] or not getattr(self, 'attacked_count', 0) >= 2:
                    return False
                plan = self.generic_payment(2, exclude=permanent)
                if plan is None:
                    return False
                self.pay(plan)
                permanent['tap'] = True
                self.draw(source=n)
                return True
            if n == "Shizo, Death's Storehouse" and ability == 'fear':
                if (permanent['tap'] or target not in self.board or not target['cre']
                    or target['token'] or 'Legendary' not in self.card_type(target['n'])):
                    return False
                sources = [(p, o, r) for p, o, r in self.sources('Zurgo Stormrender')
                           if p is not permanent and any('B' in opt for opt in o)]
                if not sources:
                    return False
                p = sources[0][0]
                p['tap'] = True
                permanent['tap'] = True
                target['fear'] = True
                return True
            return False

        def cast_triggers(self, n):
            if n not in SUPPORTED:
                raise NotImplementedError('Unsupported spell: ' + n)
            # No cast triggers are present in the narrow scenario.
            if any(self.z_count(x) for x in ('Esper Sentinel',)):
                raise NotImplementedError('Cast trigger not yet connected')

        def haste(self):
            return self.has('Rising of the Day') or super().haste()

        def effective_power(self, p):
            power = super().effective_power(p)
            if p['n'] == 'Adeline, Resplendent Cathar':
                power += len(self.creatures()) - p['p']
            if p['cre'] and self.has("Warleader's Call"):
                power += 1
            if (p['cre'] and not p['token'] and
                'Legendary' in self.card_type(p['n']) and self.has('Rising of the Day')):
                power += 1
            return power

        def effective_toughness(self, p):
            return super().effective_toughness(p) + int(
                p['cre'] and self.has("Warleader's Call"))

        def resolve(self, n):
            if n == 'Grand Crescendo':
                from attack_events import SPECS
                self.z_create(SPECS['Citizen'], self.current_x)
                for p in self.creatures():
                    p['indestructible'] = True
                self.grave.append(n)
            elif n in ('Rising of the Day', "Warleader's Call"):
                self.addperm(n)
            else:
                super().resolve(n)

        def enter_cre(self, p):
            self.z_enter(p)

        def cast(self, n, plan):
            if n != 'Zurgo Stormrender':
                return super().cast(n, plan)
            if self.has(n):
                raise ValueError('Commander already on battlefield')
            self.pay(plan)
            self.cmdcasts += 1
            self.casts += 1
            self.cast_log.append((self.turn, n))
            p = self.addperm(n)
            self.enter_cre(p)
            if self.commander_turn is None:
                self.commander_turn = self.turn

        def combat(self):
            # The scenario has no blockers or opponent actions.
            attackers = [p for p in self.creatures()
                         if not p['tap'] and self.z_ready(p)]
            self.attacked_count = len(attackers)
            self.z_declare([(p, 0) for p in attackers])
            for p in list(self.creatures()):
                if p.get('attacking'):
                    self.damage(self.effective_power(p), p['n'] == 'Zurgo Stormrender')
            # Sacrifice a doomed attacking token before combat ends when
            # Bombardment provides damage and Zurgo can still draw.
            if self.has('Goblin Bombardment'):
                outlet = self.permanents('Goblin Bombardment')[0]
                for p in list(self.creatures()):
                    if p.get('attacking') and p['token'] and p.get('sacrifice_end'):
                        self.z_sacrifice(outlet, p)
            for p in self.board:
                p['attacking'] = False

        def mainphase(self):
            if getattr(self, '_belladonna_turn', None) != self.turn:
                self._belladonna_turn = self.turn
                self.belladonna_resolved = 0
            if self.combat_done:
                self.z_end_step()
                for p in self.board:
                    p.pop("indestructible", None)
                return
            # Re-evaluate available mana after each resolved spell.
            for _ in range(12):
                chosen = None
                for n in candidates(self.hand, self.has('Zurgo Stormrender')):
                    x = 0
                    if n == 'Grand Crescendo':
                        x = next((v for v in range(8, 0, -1) if self.payment(n, v)), 0)
                        if not x:
                            continue
                    plan = self.payment(n, x)
                    if plan is not None:
                        self.planned_x = {n: x}
                        chosen = (n, plan)
                        break
                if chosen is None:
                    break
                self.cast(*chosen)


        def run_scenario(self):
            # Game.run owns turn progression, untapping, draws and land play.
            # The scenario has no postcombat actions before its end step.
            return self.run(turns=4)

    return ZurgoGame
