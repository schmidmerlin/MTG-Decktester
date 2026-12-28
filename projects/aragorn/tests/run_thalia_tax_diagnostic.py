"""Paired B4 diagnostic of Thalia's self and opponent spell taxes.

The body remains in all four arms. This is a counterfactual rules experiment,
not a legal deck variant. No main-list or shared engine files are changed.
"""
import argparse
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import gzip
import hashlib
import json
import random
import signal
import traceback

# Install the same pilot and shared card rules as the package sample.
import run_package_discovery
import run_current
from run_current import Four, PLANS
import bridge
import sim

TH = "Thalia, Guardian of Thraben"
AR = "Aragorn, the Uniter"
FREE = {"Fierce Guardianship", "Flawless Maneuver"}
ROOT = Path(__file__).resolve().parents[3]
MODES = ((False, False), (True, False), (False, True), (True, True))

_original_cost = bridge.Hero.cost_for
_original_cast = bridge.Hero.cast_triggers
_original_flare = run_current.flare_payment


def cost(g, name, x=0):
    table = getattr(g, "table", None)
    own = getattr(table, "self_tax", True)
    taxed = g.has(TH)
    if name in FREE and g.has(AR):
        return int(taxed and own), [], []
    if taxed and not own:
        # Suppress only Thalia while computing costs, before other reductions.
        previous = g.has
        had_override = "has" in g.__dict__
        saved = g.__dict__.get("has")
        g.has = lambda n: False if n == TH else previous(n)
        try:
            return _original_cost(g, name, x)
        finally:
            if had_override:
                g.has = saved
            else:
                del g.has
    return _original_cost(g, name, x)


def flare(g):
    table = getattr(g, "table", None)
    if getattr(table, "self_tax", True) or not g.has(TH):
        return _original_flare(g)
    plan = g.payment(run_current.FLARE)
    if plan:
        return plan, None
    for sacrifice in sorted(run_current.sacrifices(g),
                            key=lambda p: (g.iskey(p), g.effective_power(p))):
        index = g.board.index(sacrifice)
        g.board.pop(index)
        try:
            plan = g.paycost((0, [], []))
        finally:
            g.board.insert(index, sacrifice)
        if plan:
            return plan, sacrifice
    return None, None


def cast_triggers(g, name, *args, **kwargs):
    t = getattr(g, "table", None)
    if t is not None and hasattr(t, "tax_stats"):
        if g.has(TH) and not sim.iscre(name):
            t.tax_stats["own_noncreature_cast_with_thalia"] += 1
            if name in FREE and g.has(AR):
                t.tax_stats["own_commander_free_spell_with_thalia"] += 1
    return _original_cast(g, name, *args, **kwargs)


bridge.Hero.cost_for = cost
bridge.Hero.cast_triggers = cast_triggers
run_current.flare_payment = flare


class TaxTable(Four):
    def __init__(self, seed, pod, self_tax, enemy_tax):
        self.self_tax, self.enemy_tax = self_tax, enemy_tax
        self.tax_stats = Counter()
        super().__init__(seed, pod)

    def tax(self):
        return int(self.enemy_tax and self.g.has(TH))

    def attempt(self, i):
        # Preserve the other stax checks in Four.attempt in every arm.
        q, p = self.plans[i], self.players[i]
        if not q["enabled"] or q["done"] or p.turns < q["start"]:
            return
        line = q["line"]
        if "piece" not in q and self.players[0].alive:
            for x in self.pieces(0):
                if line in getattr(x, "blocks", ()) and not (line == "free" and self.tax()):
                    return
            if line in ("spell", "grave", "reanimate", "free", "artifact") and self.tax():
                base = dict(spell=6, grave=3, reanimate=2, free=0, artifact=3)[line]
                if p.mana < base + 1:
                    self.note("combo_delayed", player=i, reason=TH, line=line)
                    self.tax_stats["enemy_combo_delayed_by_tax"] += 1
                    return
                self.spend(i, 1, "tax")
                self.tax_stats["enemy_tax_paid_on_combo"] += 1
        self.line, self.caster = line, i
        return super(Four, self).attempt(i)

    def select_answer(self, i, kind, target=None):
        if not i:
            return super().select_answer(i, kind, target)
        for c in self.options(i, kind):
            s = c["spell"]
            if kind == "counter" and s.scope == "noncreature" and getattr(self, "counter_window", "") in ("unit", "commander"):
                continue
            if target is not None and not __import__("profile_answers").permits(s.scope, target.card_types):
                continue
            if s.speed == "sorcery" and kind == "remove" and self.active != i:
                continue
            if target is not None and s.mode in ("fight", "creature_damage") and not any(u.power >= target.tough for u in self.units(i)):
                continue
            if target is not None and not self.legal(target, s.mode, i):
                continue
            if self.can_spend(i, s.cost + self.tax()):
                return c
        return None

    def answer(self, i, kind, why):
        if not i or not hasattr(self.players[i], "response_pool"):
            return super().answer(i, kind, why)
        target = getattr(self, "response_target", None) if kind == "remove" else None
        self.counter_window = why if kind == "counter" else ""
        c = self.select_answer(i, kind, target)
        self.counter_window = ""
        if not c:
            return False
        s = c["spell"]
        if not self.spend(i, s.cost + self.tax(), kind):
            return False
        if self.tax():
            self.tax_stats["enemy_tax_paid_on_answer"] += 1
        c["used"] = True
        self.refresh_answers(i)
        self.stats["used_" + kind] += 1
        self.note("answer", player=i, kind=kind, reason=why)
        self.note("opponent_spell", player=i, name=s.name, kind=kind, cost=s.cost + self.tax())
        return True

    def answer_specific(self, i, c, kind, cost=None):
        s = c["spell"]
        price = (s.cost if cost is None else cost) + (self.tax() if i else 0)
        if not self.spend(i, price, kind):
            return False
        if i and self.tax():
            self.tax_stats["enemy_tax_paid_on_answer"] += 1
        c["used"] = True
        self.refresh_answers(i)
        self.stats["used_" + kind] += 1
        self.note("answer", player=i, kind=kind, reason="develop")
        self.note("opponent_spell", player=i, name=s.name, kind=kind, cost=price)
        return True


def timeout(signum, frame):
    raise TimeoutError("15 second game budget")


def job(args):
    index, own, enemy = args
    seed = 25100000 + 8 * (index // 4) + index % 4
    pod = random.Random(26000000 + index).choices(list(PLANS), weights=[v[0] for v in PLANS.values()], k=3)
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(15)
    try:
        t = TaxTable(seed, pod, own, enemy)
        t.stop_on_pilot_loss = True
        t.roundtrip()
        outcome = "win" if t.winner == 0 else "loss" if t.winner not in (None, -1) else "draw" if t.winner == -1 else "limit"
        return dict(index=index, seed=seed, pod=pod, self_tax=own, enemy_tax=enemy,
                    outcome=outcome, round=t.round, route=t.reason,
                    stats=dict(t.tax_stats))
    except TimeoutError:
        return dict(index=index, seed=seed, self_tax=own, enemy_tax=enemy, outcome="limit", route="timeout")
    except Exception:
        return dict(index=index, seed=seed, self_tax=own, enemy_tax=enemy, outcome="error", error=traceback.format_exc())
    finally:
        signal.alarm(0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 8:
        p.error("Use 1–300 paired seeds and 1–8 workers")
    if not a.execute:
        print("Plan:", a.games, "paired seeds x 4 tax settings")
        return
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket="B4", seeds=a.games, modes=MODES, seed_schedule="25100000 + 8*(index//4) + index%4",
                    pod_schedule="run_current weighted PLANS, 26000000 + index",
                    body_retained=True, corrected_free_spells=sorted(FREE),
                    correction="Named opponent response spells pay Thalia tax in taxed arms",
                    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (a.out / "run.json").write_text(json.dumps(dict(manifest, status="running"), indent=2))
    jobs = [(i, own, enemy) for i in range(a.games) for own, enemy in MODES]
    counts = Counter()
    with gzip.open(a.out / "games.jsonl.gz", "xt", encoding="utf8") as f, Pool(a.workers) as pool:
        for row in pool.imap(job, jobs, chunksize=1):
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            counts[str((row["self_tax"], row["enemy_tax"], row["outcome"]))] += 1
            if row["outcome"] == "error":
                raise RuntimeError(row["error"])
    (a.out / "run.json").write_text(json.dumps(dict(manifest, status="finished", counts=counts), indent=2))
    print(dict(counts))


if __name__ == "__main__":
    main()
