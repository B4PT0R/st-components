import inspect
from pathlib import Path
from textwrap import dedent

from st_components.elements import code, container, expander, markdown, tabs


def excerpt(key, explanation, *parts):
    """Show short definitions or simplified usage next to a live example."""
    snippets = [
        dedent(part if isinstance(part, str) else inspect.getsource(part)).strip()
        for part in parts
    ]
    return container(key=key)(
        markdown(key="guide")(explanation),
        code(key="code", language="python", wrap_lines=True)("\n\n".join(snippets)),
    )


def source_view(path, *, key="source", label="View full example source"):
    return expander(key=key, label=label, expanded=False)(
        code(key="code", language="python")(Path(path).read_text(encoding="utf-8"))
    )


def project_source(root, *files):
    """Keep the entrypoint, shared components and pages browsable together."""
    return expander(key="source", label="View full example source", expanded=False)(
        tabs(key="files", tabs=list(files))(*[
            code(key=f"file_{i}", language="python")((root / name).read_text(encoding="utf-8"))
            for i, name in enumerate(files)
        ])
    )
