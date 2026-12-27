import argparse
import json
import sys
from .core import CODES, compare, read
from .demo import sample


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare recorded agent and policy releases offline")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("compare", "demo"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--json", action="store_true", help="include case-level evidence")
        if name == "compare":
            cmd.add_argument("file")
        else:
            cmd.add_argument("--corrected", action="store_true")
    lab = sub.add_parser("langgraph", help="run local ML lab and save evidence")
    lab.add_argument("--corrected", action="store_true")
    lab.add_argument("--repeats", type=int, default=2)
    lab.add_argument("-o", "--output", default="lab.json")
    dash = sub.add_parser("dashboard", help="render evidence as offline HTML")
    dash.add_argument("files", nargs="+")
    dash.add_argument("-o", "--output", default="dashboard.html")
    for provider, default in [("openai", "gpt-4.1-mini"), ("ollama", "qwen2.5:3b")]:
        cmd = sub.add_parser(provider, help="collect paired synthetic LLM evidence")
        cmd.add_argument("--model", default=default)
        cmd.add_argument("--repeats", type=int, default=1)
        cmd.add_argument("-o", "--output", default=provider+".json")
    args = parser.parse_args(argv)
    try:
        if args.command in ("openai", "ollama"):
            from pathlib import Path
            from .llm import collect
            path = Path(args.output)
            if path.suffix != ".json" or path.exists() or not path.parent.is_dir():
                raise ValueError("Choose a new .json file in an existing directory")
            doc = collect(args.command, args.model, args.repeats)
            with path.open("x", encoding="utf8") as stream:
                json.dump(doc, stream, indent=2)
            print("Recorded", path, "|", compare(doc)["status"])
            return 0
        if args.command == "dashboard":
            from .report import dashboard
            dashboard(args.files, args.output)
            print("Open", args.output)
            return 0
        if args.command == "langgraph":
            from pathlib import Path
            from .graph import lab as run_lab
            if not args.output.endswith(".json"):
                raise ValueError("Choose a .json output")
            try:
                doc = run_lab(args.corrected, args.repeats)
            except ImportError as exc:
                raise ValueError(f"Install the lab extra (pip install '.[lab]'). {exc}") from exc
            Path(args.output).write_text(json.dumps(doc, indent=2), encoding="utf8")
            print("Recorded", args.output, "|", compare(doc)["status"])
            return 0
        result = compare(sample(args.corrected) if args.command == "demo" else read(args.file))
    except (OSError, ValueError, RecursionError) as e:
        result = {"status": "ERROR", "reason": str(e)}
    if getattr(args, "json", False):
        print(json.dumps(result, indent=2))
    elif result["status"] == "ERROR":
        print("ERROR:", result["reason"], file=sys.stderr)
    else:
        print(result["status"], "|", len(result["cases"]), "cases")
        for case in result["cases"]:
            print(f'{case["status"]:6} {case["id"]}')
            for trial in case["trials"]:
                print("  ", trial["id"], trial["pattern"])
                for cell, obs in trial["cells"].items():
                    if obs["reasons"]:
                        print("    ", cell, ", ".join(obs["reasons"]))
            if case["unstable"]:
                print("   inconsistent repeats:", ", ".join(case["unstable"]))
    return CODES[result["status"]]
