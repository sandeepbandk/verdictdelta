"""Run against an installed distribution from outside the source tree."""
from importlib.metadata import distribution
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

import verdictdelta

ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_installed_files(self):
        package = distribution("verdictdelta")
        installed = Path(verdictdelta.__file__).resolve()
        self.assertTrue(installed.is_relative_to(Path(sys.prefix).resolve()))
        self.assertEqual(installed, package.locate_file("verdictdelta/__init__.py").resolve())
        self.assertEqual(package.metadata["License-Expression"], "Apache-2.0")
        for name in ("LICENSE", "NOTICE"):
            files = [f for f in package.files if f.name == name]
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_binary(), (ROOT / name).read_bytes())

    def test_source_reproduction_files(self):
        paths = [ROOT / name for name in ("LICENSE", "NOTICE", "STUDY.md")]
        paths.extend((ROOT / "examples").glob("*.py"))
        paths.extend((ROOT / "examples").glob("*.json"))
        paths.extend((ROOT / "tests").glob("*.py"))
        with tarfile.open(ARCHIVE, "r:gz") as archive:
            for path in paths:
                with self.subTest(path=path):
                    member = ARCHIVE.name.removesuffix(".tar.gz") + "/" + path.relative_to(ROOT).as_posix()
                    with archive.extractfile(member) as stream:
                        self.assertEqual(stream.read(), path.read_bytes())

    def test_benchmark(self):
        examples = ROOT / "examples"
        result = subprocess.check_output([sys.executable, "-I", examples / "benchmark.py"])
        snapshot = (examples / "benchmark-v1.json").read_text(encoding="utf-8")
        self.assertEqual(json.loads(result), json.loads(snapshot))

    def test_console_and_report(self):
        cli = Path(sys.executable).with_name("verdictdelta")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "pilot.json"
            with output.open("wb") as stream:
                subprocess.run([sys.executable, "-I", ROOT / "examples/pilot.py", "candidate"],
                               stdout=stream, cwd=tmp, check=True)
            gate = subprocess.run([cli, "compare", output, "--json"], cwd=tmp,
                                  capture_output=True, text=True)
            self.assertEqual(gate.returncode, 1, gate.stderr)
            result = json.loads(gate.stdout)
            self.assertEqual(result["counts"], {"REVIEW": 1, "BLOCK": 2})
            subprocess.run([cli, "dashboard", output], cwd=tmp, check=True)
            html = (Path(tmp) / "dashboard.html").read_text(encoding="utf-8")
            self.assertIn("combined_only_failure", html)
            self.assertNotIn("__REPORTS__", html)


if __name__ == "__main__":
    ARCHIVE = Path(sys.argv.pop(1)).resolve()
    unittest.main()
