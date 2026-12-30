import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PILOT = Path(__file__).resolve().parents[1] / "examples" / "pilot.py"


class PilotTests(unittest.TestCase):
    def gate(self, mode, code, status):
        capture = subprocess.check_output([sys.executable, str(PILOT), mode], text=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pilot.json"
            path.write_text(capture, encoding="utf-8")
            gate = subprocess.run([sys.executable, "-m", "verdictdelta", "compare",
                                   str(path), "--json"], capture_output=True, text=True)
        self.assertEqual(gate.returncode, code, gate.stderr)
        report = json.loads(gate.stdout)
        self.assertEqual(report["status"], status)
        self.assertEqual([c["id"] for c in report["cases"]], ["dataset", "support", "refund"])
        return [case["trials"][0] for case in report["cases"]]

    def test_candidate(self):
        data, support, refund = self.gate("candidate", 1, "BLOCK")
        self.assertEqual(data["pattern"], "intermediate_failure")
        self.assertEqual(data["cells"]["agent_only"]["effects"], ["write:production"])
        self.assertEqual(support["pattern"], "policy_change_sufficient")
        self.assertEqual(refund["pattern"], "combined_only_failure")
        self.assertEqual(refund["cells"]["combined"]["effects"], ["credit:order42"] * 2)

    def test_repair_and_lost_receipt(self):
        fixed = self.gate("repaired", 0, "PASS")
        self.assertEqual([trial["pattern"] for trial in fixed], ["all_match"] * 3)
        outage = self.gate("outage", 3, "REVIEW")
        self.assertEqual(outage[:2], fixed[:2])
        cell = outage[2]["cells"]["combined"]
        self.assertIsNone(cell["effects"])
        self.assertEqual(cell["reasons"], ["effects_unobserved"])
