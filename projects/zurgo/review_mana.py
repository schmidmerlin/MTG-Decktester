"""Adapt the reviewed land rules to pieces on the Python Lab table."""
from pathlib import Path
import re
import sys

ENGINE = Path(__file__).resolve().parents[2] / 'baseline_v06' / 'engine'
if str(ENGINE) not in sys.path:
    sys.path.append(str(ENGINE))
from conditional_land_rules import BASE, FETCH, TYPES, LandContext, entry, mana_options

MODAL = {'Fell the Profane': 'Fell Mire', 'Malakir Rebirth': 'Malakir Mire'}
ROCKS = {
    'Sol Ring': ('CC',),
    'Arcane Signet': ('W', 'B', 'R'),
    'Talisman of Conviction': ('C', 'R', 'W'),
    'Talisman of Hierarchy': ('C', 'W', 'B'),
}


class ManaRules:
    def name(self, piece):
        key = self.ids.get(piece.uid)
        return key.rsplit('#', 1)[0] if key else getattr(piece, 'label', '')

    def lands(self):
        return [x for x in self.players[0].board if x.kind == 'land' and not x.phased]

    def land_context(self, exclude=None):
        lands = tuple(self.land_face(self.name(x)) for x in self.lands() if x is not exclude)
        legendary = any('Legendary' in self.carddata[self.name(x)]['type_line']
                        for x in self.units(0) if self.name(x) in self.carddata)
        # Opponent land colours are not represented by the Lab opponent model.
        return LandContext(lands, len(self.live()) - 1, legendary,
                           frozenset(getattr(self, 'opponent_land_colors', ())))

    @staticmethod
    def land_face(name):
        return MODAL.get(name, name)

    def land_mana(self, piece):
        n = self.land_face(self.name(piece))
        ctx = self.land_context(piece)
        if n == 'Reflecting Pool':
            options = set()
            for other in self.lands():
                face = self.land_face(self.name(other))
                if face not in ('Reflecting Pool', *FETCH):
                    options.update(mana_options(face, ctx))
            return tuple(sorted(options))
        return tuple(sorted(mana_options(n, ctx)))

    def land_play(self, key, *, fetched=False, pay_life=True):
        name = key.rsplit('#', 1)[0] if '#' in key else key
        face = self.land_face(name)
        if face in FETCH:
            targets = [k for k in self.library if
                       set(TYPES.get(k.rsplit('#', 1)[0], ())) & set(FETCH[face])]
            if not targets or self.players[0].life <= 1:
                return False
            self.players[0].life -= 1
            wanted = set(''.join(self.carddata[k.rsplit('#', 1)[0]].get('mana_cost') or ''
                                 for k in self.hand))
            have = set(c for x in self.lands() for c in self.land_mana(x))
            target = max(sorted(targets), key=lambda k: (
                len(set(BASE.get(k.rsplit('#', 1)[0], '')) & wanted - have),
                k.rsplit('#', 1)[0] not in ('Savai Triome', 'Shadowy Backstreet')))
            self.library.remove(target)
            self.r.shuffle(self.library)
            self.note('fetch', card=name, target=target, life=1)
            return self.land_play(target, fetched=True, pay_life=pay_life)
        tapped, life = entry(face, self.land_context(), pay_life=pay_life and self.players[0].life > 8)
        self.players[0].life -= life
        x = self.add(0, 'land')
        self.ids[x.uid] = key
        x.card_types = {'land'}
        x.tapped = tapped
        self.players[0].lands += 1
        self.note('land', card=key, tapped=tapped, life=life, fetched=fetched)
        self.sync_mana()
        return True

    def mana_sources(self):
        result = []
        for x in self.players[0].board:
            if x.tapped or x.phased:
                continue
            if x.kind == 'land':
                # Fetch lands require their own activation before payment.
                opts = self.land_mana(x)
            elif self.name(x) == '@Treasure':
                opts = tuple('WBR')
            else:
                opts = ROCKS.get(self.name(x), ())
            if opts:
                result.append((x, opts))
        return result

    def sync_mana(self):
        self.players[0].mana = sum(max(map(len, opts)) for _, opts in self.mana_sources()) + len(self.floating)

    def mana_plan(self, cost, tax=0):
        symbols = re.findall(r'\{([^}]+)\}', cost)
        if any(s not in 'WBRGC' and not s.isdigit() for s in symbols):
            raise ValueError('Unsupported mana symbol in ' + cost)
        colored = [s for s in symbols if not s.isdigit()]
        generic = tax + sum(int(s) for s in symbols if s.isdigit())
        sources = self.mana_sources()
        # Enumerate only the coloured requirements, then pay generic with
        # the least flexible remaining sources. Each permanent taps once.
        def solve(todo, used, pool):
            if not todo:
                need = generic
                plan = list(used)
                rem = list(pool)
                take = min(need, len(rem))
                del rem[:take]
                need -= take
                for x, opts in sorted(sources, key=lambda s: (len(s[1]), -max(map(len, s[1])))):
                    if not need:
                        break
                    if any(y is x for y, _ in plan):
                        continue
                    out = max(opts, key=len)
                    plan.append((x, out))
                    need -= min(need, len(out))
                    rem.extend(out[min(len(out), generic):] if False else ())
                    if len(out) > 0:
                        # Any unused mana remains available in this step.
                        spent = min(len(out), generic) if False else 0
                if need:
                    return None
                # Reconstruct the pool after paying all symbols.
                available = list(self.floating)
                for _, out in plan:
                    available.extend(out)
                for col in colored:
                    available.remove(col)
                del available[:generic]
                return plan, available
            col = todo[0]
            if col in pool:
                remaining = list(pool)
                remaining.remove(col)
                answer = solve(todo[1:], used, remaining)
                if answer is not None:
                    # Pool used for coloured payments is reconstructed below.
                    return answer
            for x, opts in sorted(sources, key=lambda s: len(s[1])):
                if any(y is x for y, _ in used):
                    continue
                for out in opts:
                    if col in out:
                        rest = list(pool) + list(out)
                        rest.remove(col)
                        answer = solve(todo[1:], used + [(x, out)], rest)
                        if answer is not None:
                            return answer
            return None
        return solve(colored, [], list(self.floating))

    def pay_mana(self, cost, tax=0, why='cast'):
        plan = self.mana_plan(cost, tax)
        if plan is None:
            return False
        sources, rest = plan
        for x, out in sources:
            x.tapped = True
            n = self.name(x)
            if n in ('City of Brass', 'Mana Confluence') or (
                n in ('Battlefield Forge', 'Caves of Koilos', 'Talisman of Conviction',
                      'Talisman of Hierarchy') and any(c in 'WBR' for c in out)):
                self.players[0].life -= 1
        spent = len(self.floating) + sum(len(out) for _, out in sources) - len(rest)
        self.floating = rest
        for x, _ in sources:
            if self.name(x) == '@Treasure':
                self.remove(x, 'sacrifice', 'treasure_mana', 0)
        self.stats['mana_spent'] += spent
        self.note('mana', player=0, cost=spent, reason=why,
                  sources=[self.name(x) for x, _ in sources])
        self.sync_mana()
        return True

    def spend(self, i, cost, why):
        if i != 0:
            return super().spend(i, cost, why)
        return self.pay_mana('{%d}' % cost, why=why)
