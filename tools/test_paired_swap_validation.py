import csv
import json
import tempfile
import unittest
from pathlib import Path

from paired_swap_validation import validate_paired_report


class PairedSwapValidationTests(unittest.TestCase):
    def test_counts_and_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            meta=dict(status="passed",variants=1,games_per_variant=300,candidates=["A"],slots=["B"])
            (p/"swap_validation.json").write_text(json.dumps(meta))
            row=dict(id=0,incoming="A",outgoing="B",lands=36,wins=80,valid=300,limits=0,
                     paired_n=300,candidate_only=30,reference_only=25,wr=80/3,
                     reference_wr=25,delta_pp=100*5/300,lo_pp=-3,hi_pp=6,p=.5,holm_p=.5)
            def write():
                with (p/"swaps.csv").open("w",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=row);w.writeheader();w.writerow(row)
            write();(p/"report.html").touch()
            self.assertEqual(validate_paired_report(p)["status"],"passed")
            row["delta_pp"]=9;write()
            with self.assertRaises(ValueError):validate_paired_report(p)


if __name__=="__main__":unittest.main()
