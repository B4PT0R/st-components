"""Translate between modict paths and Streamlit's string identities."""
import re

from modict import Path

from .errors import StcValueError


def validate_key(key):
    if not isinstance(key, str) or not key:
        raise StcValueError(f"Invalid key {key!r}: use a non-empty string.")


def fiber_key(path):
    """Keep the existing app.panel spelling for ordinary widget keys."""
    return str(path).removeprefix("$").removeprefix(".")


def resolve_key(expr, *, relative_to=None):
    """A leading $ selects the App; modict.Path values are absolute."""
    if not isinstance(expr, (str, Path)):
        raise StcValueError("Expected a JSONPath string or modict.Path.")
    try:
        path = Path(expr)
    except Exception as exc:
        raise StcValueError(f"Expected a single component path, got {expr!r}.") from exc
    # modict normalizes both .* and ['*'] to the same literal key.
    if isinstance(expr, str) and "*" in path:
        unquoted = re.sub(r"""(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")""", "", expr)
        if "*" in unquoted:
            raise StcValueError("A ref requires a single path. Quote a literal '*' key.")
    for key in path:
        validate_key(key)
    if isinstance(expr, str) and not expr.lstrip().startswith("$"):
        return fiber_key(Path(relative_to) + path) if relative_to else fiber_key(path)
    return fiber_key(Path(("app",)) + path)
