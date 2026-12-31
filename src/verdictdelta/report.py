"""Standalone HTML with no remote assets."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .core import compare, read


def dashboard(files, output):
    destination = Path(output)
    sources = [Path(f) for f in files]
    if not sources:
        raise ValueError("Supply at least one evidence file")
    if destination.suffix.lower() != ".html" or destination.is_symlink():
        raise ValueError("Choose a separate .html output")
    if destination.exists() and (
        not destination.is_file() or destination.stat().st_nlink > 1
        or any(destination.samefile(source) for source in sources)
    ):
        raise ValueError("Choose a separate, unlinked .html output")
    reports = [dict(name=f.name, result=compare(read(f))) for f in sources]
    payload = json.dumps(reports).replace("<", r"\u003c")
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    # Replace the directory entry without ever truncating a linked target.
    stream = NamedTemporaryFile(dir=destination.parent, mode="w", encoding="utf8", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(template.replace("__REPORTS__", payload))
        temporary.replace(destination)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
