import importlib.util
from pathlib import Path
import tempfile
import unittest

from verdictdelta import compare
from verdictdelta.graph import lab, collect
from verdictdelta.report import dashboard

EX = Path(__file__).resolve().parents[1] / "examples"


class LabTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("langgraph") and importlib.util.find_spec("sklearn"), "requires lab extra")
    def test_actual_graph(self):
        result = compare(lab())
        self.assertEqual(result["counts"], {"BLOCK": 1, "PASS": 3})
        trials = result["cases"][0]["trials"]
        self.assertEqual(len(trials), 2)
        for trial in trials:
            self.assertEqual(trial["pattern"], "combined_only_failure")
            self.assertEqual(trial["cells"]["combined"]["effects"], ("send:T42",))
        self.assertEqual(compare(lab(True))["counts"], {"PASS": 4})

    def test_isolation(self):
        class Graph:
            def __init__(self, journal):
                self.journal = journal

            def invoke(self, data):
                self.journal.append(data["messages"].pop())
                return dict(decision="ALLOW")
        case = dict(id="a", fixture="b", expected=dict(decision="ALLOW", effects=["write"]),
                    input=dict(messages=["write"]))
        doc = collect(["v1","v2"], ["p1","p2"], [case], lambda a,p,j: Graph(j), 3)
        self.assertEqual(compare(doc)["status"], "PASS")
        self.assertEqual(case["input"]["messages"], ["write"])

    def test_dashboard(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "results.html"
            dashboard([EX/"candidate-graph.json", EX/"repaired-graph.json"], target)
            html = target.read_text()
            self.assertIn("combined_only_failure", html)
            self.assertIn("approval-restored", html)
            self.assertNotIn("__REPORTS__", html)
            with self.assertRaises(ValueError):
                dashboard([EX/"review.json"], Path(folder)/"bad.json")
