"""Auftrag 1 diagnostic adapter for the existing Python Lab table.

Only the separate fixture is supported. No submitted deck cards are inferred
from generic creature metadata.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "baseline_v06" / "Lab"
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from pilot import Pilot
import b3
import b4

FIXTURE = Path(__file__).with_name("playable_fixture.json")


def load_fixture():
    data = json.loads(FIXTURE.read_text(encoding="utf8"))
    cards = {}
    for group in [data["commander"], *data["cards"]]:
        for index in range(group.get("count", 1)):
            key = f"{group['name']}#{index + 1}"
            if key in cards:
                raise ValueError(f"Duplicate slot {key}")
            cards[key] = group
    if len(cards) != 100 or next(iter(cards)) != "Zurgo Stormrender#1":
        raise ValueError("Expected Zurgo and 99 fixture slots")
    return cards


class ZurgoPilot(Pilot):
    """Coloured basic mana, ordinary creatures and Zurgo's mobilize/leave trigger."""

    def prepare(self, cards):
        super().prepare(cards)
        self.sources = []
        self.attacking_ids = set()
        self.delayed_tokens = set()

    def payment(self, symbols, extra_generic=0):
        """Return indices of distinct untapped basic sources, or None."""
        chosen = []
        for color in symbols:
            if color.isdigit():
                continue
            index = next((i for i, source in enumerate(self.sources)
                          if not source[1] and i not in chosen and source[0] == color), None)
            if index is None:
                return None
            chosen.append(index)
        generic = sum(int(c) for c in symbols if c.isdigit()) + extra_generic
        available = [i for i, (_, tapped) in enumerate(self.sources)
                     if not tapped and i not in chosen]
        if len(available) < generic:
            return None
        return chosen + available[:generic]

    def spend(self, i, cost, why):
        if i != 0:
            return super().spend(i, cost, why)
        plan = self.payment(str(cost))
        if plan is None:
            return False
        return self.pay_sources(plan, why)

    def pay_sources(self, plan, why):
        p = self.players[0]
        if len(set(plan)) != len(plan) or any(self.sources[i][1] for i in plan):
            raise ValueError("Invalid mana payment")
        for i in plan:
            self.sources[i][1] = True
        p.mana -= len(plan)
        self.stats["mana_spent"] += len(plan)
        self.note("mana", player=0, cost=len(plan), colors=[self.sources[i][0] for i in plan],
                  reason=why, left=p.mana)
        return True

    def remove(self, x, mode, cause, actor):
        owner = self.owner(x)
        attacking = x.uid in getattr(self, "attacking_ids", set())
        ok = super().remove(x, mode, cause, actor)
        if ok and mode != "phase" and owner == 0 and x.token:
            self.delayed_tokens.discard(x.uid)
            if any(p.commander for p in self.units(0)):
                if attacking:
                    self.note("zurgo_trigger", mode="draw", token=x.uid)
                    self.draw("Zurgo Stormrender")
                else:
                    self.note("zurgo_trigger", mode="drain", token=x.uid)
                    for j in self.live():
                        if j != 0:
                            self.players[j].life -= 1
        return ok

    def after_attackers(self, i, attacks):
        parent = getattr(super(), "after_attackers", None)
        if parent:
            parent(i, attacks)
        if i != 0:
            return
        self.attacking_ids = {a.uid for a, _ in attacks}
        if any(a.commander for a, _ in attacks):
            defender = next(j for a, j in attacks if a.commander)
            token = self.add(0, "unit", 1, 1, ("red",), token=True)
            token.tapped = True
            self.attacking_ids.add(token.uid)
            self.delayed_tokens.add(token.uid)
            attacks.append((token, defender))
            self.note("mobilize", token=token.uid, defender=defender)

    def combat(self, i):
        try:
            return super().combat(i)
        finally:
            if i == 0:
                self.attacking_ids.clear()

    def own_turn(self):
        self.active = 0
        self.phase = "main"
        p = self.players[0]
        p.turns += 1
        for x in p.board:
            x.tapped = False
            x.phased = False
        for source in self.sources:
            source[1] = False
        p.mana = len(self.sources)
        self.draw("turn")
        if not p.alive:
            return
        land = next((k for k in self.hand if self.cards[k]["kind"] == "land"), None)
        if land:
            self.hand.remove(land)
            self.sources.append([self.cards[land]["color"], False])
            p.lands += 1
            p.mana += 1
            self.note("land", card=land)
        while p.alive and self.winner is None:
            options = []
            commander_available = not any(x.commander for x in self.units(0))
            for k in self.hand + ([self.cmd] if commander_available else []):
                c = self.cards[k]
                if c["kind"] != "unit":
                    continue
                symbols = c["mana"]
                tax = 2 * p.cmd_casts if k == self.cmd else 0
                plan = self.payment(symbols, tax)
                if plan is not None:
                    options.append((k == self.cmd, c["cost"], k, plan))
            if not options:
                break
            _, _, k, plan = max(options)
            c = self.cards[k]
            self.pay_sources(plan, "cast:" + k)
            if k == self.cmd:
                p.cmd_casts += 1
            else:
                self.hand.remove(k)
            self.note("cast", card=k, cost=len(plan))
            countered = self.counter_development(0, "commander" if k == self.cmd else "unit")
            self.note("resolution", card=k, success=not countered)
            if countered:
                continue
            x = self.add(0, "unit", c["power"], c["tough"],
                         tuple(c.get("traits", [])) + tuple(
                             {"W": "white", "R": "red", "B": "black"}[col]
                             for col in sorted(set(c["mana"]) & set("WRB"))),
                         commander=k == self.cmd)
            self.ids[x.uid] = k
            self.note("permanent", card=k, id=x.uid)
        if p.alive and self.winner is None:
            self.phase = "combat"
            self.combat(0)
        self.phase = "end"
        for token in list(self.units(0)):
            if token.uid in self.delayed_tokens:
                self.remove(token, "sacrifice", "mobilize_end_step", 0)
        self.check()


class ZurgoB3(ZurgoPilot, b3.Table):
    pass


class ZurgoB4(ZurgoPilot, b4.High):
    pass


def game(bracket, seed=710, pod=None, seat=0, limit=30):
    if bracket not in ("B3", "B4") or not 0 <= seat < 4 or limit < 15:
        raise ValueError("Invalid game settings")
    cfg = b3.calibrated() if bracket == "B3" else b4.High.default_config()
    cfg.limit = limit
    if pod is None:
        pod = (b3.sample_profiles(seed, cfg)[1:] if bracket == "B3" else
               [b4.plan(seed, i)["kind"] for i in range(3)])
    table = (ZurgoB3 if bracket == "B3" else ZurgoB4)(["pilot", *pod], seed, cfg)
    if bracket == "B4":
        table.setup()
    cards = load_fixture()
    table.prepare(cards)
    return run_table(table, bracket, seat, limit, fixture=FIXTURE.name)


def run_table(table, bracket, seat=0, limit=30, *, fixture):
    """Run the shared Python table after the caller has prepared its pilot."""
    if bracket not in ("B3", "B4") or not 0 <= seat < 4 or limit < 15:
        raise ValueError("Invalid game settings")
    for rnd in range(1, limit + 1):
        table.round = rnd
        if bracket == "B4":
            table.begin_round()
        for i in [(j - seat) % 4 for j in range(4)]:
            if i not in table.live():
                continue
            table.phase = "main"
            if i == 0:
                table.own_turn()
            else:
                table.start(i)
                table.develop(i)
                table.check()
                if table.winner is None:
                    table.combat(i)
                if table.postcombat and table.winner is None and i in table.live():
                    table.phase = "post"
                    table.develop(i)
            table.check()
            table.finish()
            if table.winner is not None:
                break
        if table.winner is not None:
            break
    if table.winner is None:
        table.reason = "technical_limit"
    outcome = {None: "limit", -1: "draw", 0: "win"}.get(table.winner, "loss")
    return dict(table.summary(), bracket=bracket, seat=seat, outcome=outcome,
                fixture=fixture, events=table.log,
                card_evaluation_ready=False)


if __name__ == "__main__":
    import argparse
    from collections import Counter

    parser = argparse.ArgumentParser(description="Play one diagnostic fixture game")
    parser.add_argument("bracket", choices=("B3", "B4"))
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = game(args.bracket, args.seed)
    with args.out.open("x", encoding="utf8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    counts = Counter(event["event"] for event in result["events"])
    print(json.dumps({"bracket": args.bracket, "seed": args.seed,
                      "outcome": result["outcome"], "round": result["round"],
                      "reason": result["reason"], "events": dict(counts)}, sort_keys=True))
