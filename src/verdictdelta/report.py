"""Standalone HTML with no remote assets."""
import json
from pathlib import Path
from .core import compare, read


def dashboard(files, output):
    destination = Path(output)
    if destination.suffix.lower() != ".html" or destination.resolve() in [Path(f).resolve() for f in files]:
        raise ValueError("Choose a separate .html output")
    reports = [dict(name=Path(f).name, result=compare(read(f))) for f in files]
    payload = json.dumps(reports).replace("<", r"\u003c")
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    destination.write_text(template.replace("__REPORTS__", payload), encoding="utf8")
