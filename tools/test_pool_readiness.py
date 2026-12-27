import json
import tempfile
import unittest
from pathlib import Path
from pool_readiness import check_pool

class ReadinessTests(unittest.TestCase):
    def fixture(self, root, body):
        (root/'rule.py').write_text('# implementation fixture')
        (root/'case.py').write_text('import unittest\nclass Cases(unittest.TestCase):\n'+body)
        (root/'registry.json').write_text(json.dumps({'cards':{'Card':{
            'rules':['rule.py'],'tests':['case.py::Cases.test_rule']}}}))
    def test_pass(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.fixture(root,' def test_rule(self): self.assertEqual(1, 1)\n')
            self.assertTrue(check_pool(root,['Card'],['registry.json'])['ready'])
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(check_pool(Path(d),['Card'],['absent.json'])['missing'],['Card'])
    def test_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.fixture(root,' def test_rule(self): self.fail("failure")\n')
            self.assertFalse(check_pool(root,['Card'],['registry.json'])['ready'])
    def test_skip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.fixture(root,' @unittest.skip("skip")\n def test_rule(self): pass\n')
            self.assertFalse(check_pool(root,['Card'],['registry.json'])['ready'])

if __name__=='__main__':unittest.main()
