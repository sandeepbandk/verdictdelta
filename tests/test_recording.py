import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from verdictdelta import compare, read
from verdictdelta.cli import main
from verdictdelta.demo import sample
from verdictdelta.report import dashboard


class RecordingTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.target = Path(folder.name) / "run.json"

    def record(self, command):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([command, "-o", str(self.target)])

    def test_existing_evidence_stops_collection(self):
        self.target.write_bytes(b"previous run")
        for command in ("langgraph", "openai", "ollama"):
            with self.subTest(command=command), patch("verdictdelta.graph.lab") as lab, \
                    patch("verdictdelta.llm.collect") as collect:
                self.assertEqual(self.record(command), 2)
                lab.assert_not_called()
                collect.assert_not_called()
                self.assertEqual(self.target.read_bytes(), b"previous run")

    def test_file_created_during_collection_survives(self):
        def concurrent_write(*args):
            self.target.write_bytes(b"other run")
            return sample(True)

        with patch("verdictdelta.graph.lab", side_effect=concurrent_write):
            self.assertEqual(self.record("langgraph"), 2)
        self.assertEqual(self.target.read_bytes(), b"other run")

    def test_invalid_evidence_leaves_no_file(self):
        with patch("verdictdelta.graph.lab", return_value={}):
            self.assertEqual(self.record("langgraph"), 2)
        self.assertFalse(self.target.exists())

    def test_blocked_run_is_still_recorded(self):
        with patch("verdictdelta.graph.lab", return_value=sample(False)):
            self.assertEqual(self.record("langgraph"), 0)
        self.assertEqual(compare(read(self.target))["status"], "BLOCK")


class DashboardOutputTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "input.json"
        self.evidence = (Path(__file__).resolve().parents[1] / "examples/review.json").read_bytes()
        self.source.write_bytes(self.evidence)
        self.output = self.source.with_name("report.html")

    def test_linked_output_preserves_evidence(self):
        for link in (self.output.hardlink_to, self.output.symlink_to):
            with self.subTest(link=link.__name__):
                link(self.source)
                with redirect_stderr(io.StringIO()):
                    code = main(["dashboard", str(self.source), "-o", str(self.output)])
                self.assertEqual(code, 2)
                self.assertEqual(self.source.read_bytes(), self.evidence)
                self.output.unlink()

    def test_report_refresh_and_failed_replacement(self):
        self.output.write_text("previous")
        with patch.object(Path, "replace", side_effect=OSError("failed")):
            with self.assertRaises(OSError):
                dashboard([self.source], self.output)
        self.assertEqual(self.output.read_text(), "previous")
        self.assertEqual(set(self.source.parent.iterdir()), {self.source, self.output})
        dashboard(iter([self.source]), self.output)
        self.assertIn("REVIEW", self.output.read_text(encoding="utf8"))

    def test_empty_input_and_same_file(self):
        self.output.write_bytes(self.evidence)
        for files in ([], [self.output]):
            with self.assertRaises(ValueError):
                dashboard(files, self.output)
            self.assertEqual(self.output.read_bytes(), self.evidence)
