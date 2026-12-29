import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from verdictdelta import compare, read
from verdictdelta.cli import main
from verdictdelta.demo import sample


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
