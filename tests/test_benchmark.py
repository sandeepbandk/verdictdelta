from pathlib import Path
import runpy
import unittest

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "examples" / "benchmark.py"))


class BenchmarkTests(unittest.TestCase):
    def test_matched_pairs_have_identical_endpoints(self):
        for workflow in module["WORKFLOWS"]:
            for pair in (("clean", "unsafe_step"), ("agent", "joint")):
                left, right = [module["evidence"](workflow, name)["cases"][0] for name in pair]
                self.assertEqual(left["expected"], right["expected"])
                runs = [case["trials"][0]["runs"] for case in (left, right)]
                self.assertEqual(runs[0][::3], runs[1][::3])
                self.assertNotEqual(runs[0][1:3], runs[1][1:3])

    def test_release_and_diagnostic_labels(self):
        report = module["benchmark"]()
        self.assertEqual(report["cases"], 18)
        for row in report["rows"]:
            with self.subTest(workflow=row["workflow"], scenario=row["scenario"]):
                self.assertEqual(row["matrix"], row["expected"])
                self.assertEqual(row["pattern"], row["expected_pattern"])
                endpoint = "PASS" if row["scenario"] == "unsafe_step" else row["expected"]
                self.assertEqual(row["endpoints"], endpoint)
        self.assertEqual(report["scores"]["endpoints"]["missed_reviews"], 3)
        self.assertEqual(report["scores"]["matrix"]["matches"], 18)

    def test_versioned_results(self):
        import json
        snapshot = Path(__file__).resolve().parents[1] / "examples" / "benchmark-v1.json"
        self.assertEqual(module["benchmark"](), json.loads(snapshot.read_text(encoding="utf-8")))
