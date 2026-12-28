import unittest

import run_spellseeker_all_nonlands as screen


class SpellseekerScreenTests(unittest.TestCase):
    def test_actual_executor_receives_each_planned_deck(self):
        reference, slots, variants = screen.plan()
        engine=screen.adapter.base.engine
        original_one=engine.common.one
        seen=[]
        def capture(index):
            seen.append(set(engine.common.zones["Maindeck"]))
            return dict(outcome="limit",seed=index,route="test")
        engine.common.one=capture
        try:
            for v in variants:
                screen.task(("B4",v,screen.START))
                expected=(set(reference)-set(v["removed"]))|set(v["added"])
                self.assertEqual(seen[-1],expected,(v["id"],v["incoming"],v["outgoing"]))
        finally:
            engine.common.one=original_one

    def test_full_matrix_and_land_count(self):
        reference,slots,variants=screen.plan()
        self.assertEqual(len(variants),379)
        self.assertEqual(len({(v["incoming"],v["outgoing"]) for v in variants[1:]}),378)
        for v in variants[1:]:
            self.assertEqual(v["lands"],37 if v["incoming"]=="Starting Town" else 36)


if __name__=="__main__":unittest.main()
