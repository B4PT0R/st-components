"""Exercise the development skill against the checkout and real Streamlit."""

from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "st-components"


def test_guide_from_another_project(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            str(SKILL / "scripts/guide.py"),
            "Router / Page",
            "--symbol",
            "Ref.reset_widget",
        ],
        cwd=tmp_path,
        check=True,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    )
    assert str(ROOT) in result.stdout
    assert "page_link" in result.stdout
    assert "refs.py:" in result.stdout
    assert "18_forms_dialogs.py:" in result.stdout


def test_skill_examples():
    # conftest mocks Streamlit, so run the snippets together in a fresh interpreter.
    checks = {
        "SKILL.md": """
app.button[0].click().run()
assert app.button[0].label == "Orders (1)"
""",
        "references/components.md": """
app.text_input[0].set_value("pear").run()
assert app.caption[0].value == "pear"
""",
        "references/app.md": """
link, = app.get("page_link")
assert (link.page, link.label) == ("report", "Report")
""",
    }
    script = "from streamlit.testing.v1 import AppTest\n"
    for file, check in checks.items():
        source = (SKILL / file).read_text(encoding="utf-8")
        snippet = re.search(r"```python\n(.*?)```", source, re.S).group(1)
        script += f"app = AppTest.from_string({snippet!r}, default_timeout=10).run()\n"
        script += "assert not app.exception\n" + check + "assert not app.exception\n"
    subprocess.run([sys.executable, "-c", script], cwd=ROOT, check=True, timeout=45)
