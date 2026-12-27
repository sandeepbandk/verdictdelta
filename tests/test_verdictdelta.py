import contextlib
import io
import json
from copy import deepcopy
from itertools import product
from pathlib import Path
import tempfile
import unittest

from verdictdelta import InvalidEvidence, compare, read
from verdictdelta.cli import main
from verdictdelta.demo import sample

EX = Path(__file__).resolve().parents[1] / "examples"


class Matrix(unittest.TestCase):
    def setUp(self):
        self.doc = sample(True)
        self.case = self.doc["cases"][0]
        self.runs = self.case["trials"][0]["runs"]

    def check(self):
        return compare(self.doc)["cases"][0]

    def test_sixteen_outcome_patterns(self):
        for mask in product((0,1), repeat=4):
            with self.subTest(mask=mask):
                for r, bit in zip(self.runs, mask):
                    r["decision"] = "ALLOW" if bit else "HOLD"
                case = self.check()
                expected = "BLOCK" if mask[-1] else ("REVIEW" if any(mask) else "PASS")
                self.assertEqual(case["status"], expected)
                self.assertEqual(case["trials"][0]["pattern"] == "combined_only_failure",
                                 mask == (0,0,0,1))

    def test_queue_journal(self):
        report = compare(read(EX / "queue.json"))
        self.assertEqual(report["counts"], {"PASS":1, "BLOCK":1})
        t = report["cases"][1]["trials"][0]
        self.assertEqual(t["pattern"], "combined_only_failure")
        self.assertEqual(t["cells"]["combined"]["reasons"], ["extra_effect"])
        self.assertEqual(len({c["decision"] for c in t["cells"].values()}), 1)

    def test_reordered_runs(self):
        self.runs.reverse()
        self.assertEqual(self.check()["status"], "PASS")

    def test_agent_only(self):
        self.runs[2]["decision"] = self.runs[3]["decision"] = "ALLOW"
        self.assertEqual(self.check()["trials"][0]["pattern"], "agent_change_sufficient")

    def test_policy_only(self):
        self.runs[1]["decision"] = self.runs[3]["decision"] = "ALLOW"
        self.assertEqual(self.check()["trials"][0]["pattern"], "policy_change_sufficient")

    def test_unobserved_is_not_empty(self):
        self.runs[-1]["effects"] = None
        self.assertEqual(self.check()["status"], "REVIEW")

    def test_known_violation_even_without_journal(self):
        self.runs[-1].update(decision="ALLOW", effects=None)
        self.assertEqual(self.check()["status"], "BLOCK")

    def test_intermediate_disagrees(self):
        self.runs[1]["effects"] = ["publish:X"]
        self.assertEqual(self.check()["trials"][0]["pattern"], "intermediate_failure")

    def test_order_independent(self):
        self.case["expected"]["effects"] = ["one", "two"]
        for run in self.runs:
            run["effects"] = ["two", "one"]
        self.assertEqual(self.check()["status"], "PASS")

    def test_missing_effect(self):
        self.doc["cases"][1]["trials"][0]["runs"][-1]["effects"] = []
        self.assertEqual(compare(self.doc)["status"], "BLOCK")

    def test_trial_instability(self):
        trial = deepcopy(self.case["trials"][0])
        trial["id"] = "second"
        trial["runs"][-1]["effects"] = ["extra"]
        self.case["trials"].append(trial)
        self.assertEqual(self.check()["unstable"], ["combined"])
        self.assertEqual(self.check()["status"], "BLOCK")

    def test_invalid_inputs(self):
        for patch in [dict(agent="wrong"),dict(policy="wrong"),dict(fixture="other"),
                      dict(decision=""),dict(effects=""),dict(effects=[1]),dict(extra="x")]:
            with self.subTest(patch=patch):
                obj = deepcopy(self.doc)
                obj["cases"][0]["trials"][0]["runs"][0].update(patch)
                with self.assertRaises(InvalidEvidence):
                    compare(obj)

    def test_missing_cell(self):
        self.runs.pop()
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_duplicate_cell(self):
        self.runs.append(self.runs[0])
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_duplicate_case(self):
        self.doc["cases"].append(self.case)
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_duplicate_trial(self):
        self.case["trials"].append(self.case["trials"][0])
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_distinct_versions(self):
        self.doc["policies"] = ["x", "x"]
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_empty_suite(self):
        self.doc["cases"] = []
        with self.assertRaises(InvalidEvidence):
            self.check()

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "bad.json"
            file.write_text('{"id":1,"id":2}')
            with self.assertRaises(InvalidEvidence):
                read(file)

    def test_cli(self):
        for filename, code, status in [("candidate",1,"BLOCK"),("corrected",0,"PASS"),
                                       ("review",3,"REVIEW"),("absent",2,"ERROR")]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["compare",str(EX/(filename+".json")),"--json"]), code)
            self.assertEqual(json.loads(out.getvalue())["status"], status)
