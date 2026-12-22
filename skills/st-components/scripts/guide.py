"""Read the checkout's documentation from the target project's Python, without running app code."""

import argparse
import ast
from importlib import metadata, util
from pathlib import Path
import re
import subprocess
import sys
import tomllib


def checkout(explicit):
    cwd = Path.cwd()
    # Resolve side installs linked to skills/st-components/scripts/guide.py.
    linked_repo = Path(__file__).resolve().parents[3]
    candidates = (
        [explicit]
        if explicit
        else [
            linked_repo,
            *[root for p in (cwd, *cwd.parents) for root in (p, p / "st-components")],
        ]
    )
    for root in candidates:
        if (root / "st_components/core/app.py").is_file() and (
            root / "API_REFERENCE.md"
        ).is_file():
            return root.resolve()
    raise SystemExit(
        "Cannot find st-components sources. Pass --repo PATH or inspect the installed package."
    )


def report(root):
    project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
    print(f"Checkout {root} ({project['version']})")
    if (root / ".git").exists():
        try:
            subprocess.run(
                ["git", "--no-optional-locks", "-C", str(root), "status", "-sb"],
                check=False,
            )
        except FileNotFoundError:
            pass
    print(f"Interpreter {sys.executable}")
    # Running a script puts its directory first. Model python -m from the caller's cwd.
    sys.path[0] = str(Path.cwd())
    spec = util.find_spec("st_components")
    origin = Path(spec.origin).resolve() if spec and spec.origin else None
    print(f"Resolved st_components: {origin}")
    local = origin == root / "st_components/__init__.py"
    for dist in (
        ("streamlit", "modict") if local else ("st-components", "streamlit", "modict")
    ):
        try:
            print(dist, metadata.version(dist), "(distribution)")
        except metadata.PackageNotFoundError:
            print(dist, "no distribution metadata")
    if not local:
        print(
            "Runtime mismatch. Keep the checkout as API target and test against it via PYTHONPATH."
        )


def sections(path):
    current = None
    fenced = False
    result = {}
    for line in path.read_text("utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            current = line[3:].strip()
            result[current] = []
        elif current and "Back to top](#" not in line:
            result[current].append(line)
    return result


def locate(root, symbol):
    parts = symbol.split(".")
    found = False
    for path in sorted((root / "st_components").rglob("*.py")):
        body = ast.parse(path.read_text("utf-8-sig")).body
        for part in parts:
            node = next(
                (
                    x
                    for x in body
                    if isinstance(
                        x, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                    and x.name == part
                ),
                None,
            )
            if node is None:
                break
            body = node.body
        else:
            print(f"{path.relative_to(root)}:{node.lineno}-{node.end_lineno}")
            found = True
    if not found:
        print(
            f"No static definition for {symbol}. Check re-exports and generated wrappers."
        )
    token = re.compile(r"\b" + re.escape(parts[-1]) + r"\b")
    for folder in ("examples", "tests"):
        hits = []
        for path in sorted((root / folder).rglob("*.py")):
            source = path.read_text("utf-8-sig")
            match = token.search(source)
            if match:
                line = source.count("\n", 0, match.start()) + 1
                hits.append(f"{path.relative_to(root)}:{line}")
        print(folder, ", ".join(hits[:8]) or "no literal matches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path)
    parser.add_argument(
        "--symbol", action="append", default=[], help="Class, function or Class.method"
    )
    parser.add_argument(
        "--readme",
        action="store_true",
        help="Use README.md instead of API_REFERENCE.md",
    )
    parser.add_argument("topics", nargs="*", help="Section names or unique substrings")
    args = parser.parse_args()
    root = checkout(args.repo)
    report(root)
    doc = root / ("README.md" if args.readme else "API_REFERENCE.md")
    index = sections(doc)
    if not args.topics and not args.symbol:
        print(doc.name, " | ".join(index))
    for topic in args.topics:
        names = [name for name in index if topic.casefold() == name.casefold()]
        names = names or [name for name in index if topic.casefold() in name.casefold()]
        if len(names) != 1:
            parser.error(f"{topic!r}: choose from {names or list(index)}")
        print(f"\n## {names[0]}")
        print("\n".join(index[names[0]]).strip())
    for symbol in args.symbol:
        print(f"\n{symbol}")
        locate(root, symbol)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    main()
