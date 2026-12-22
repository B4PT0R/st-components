# Verify the right code

## Development source

From the target application's working directory, compare the guide's checkout and resolved module. The checkout is the source of truth. For a test with a different installed version, prepend the selected checkout to the child process path. Preserve the existing environment. For example, run this from the app root with its interpreter and replace the sibling path if necessary.

```python
import os
from pathlib import Path
import subprocess
import sys

repo = Path("../st-components").resolve()
env = os.environ.copy()
env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(repo), env.get("PYTHONPATH")]))
subprocess.run([sys.executable, "-c",
                "import st_components as s; print(s.__file__, s.__version__)"],
               env=env, check=True)
subprocess.run([sys.executable, "-m", "pytest", "-q"], env=env, check=True)
```

Check the actual file before interpreting results. A cwd package can shadow PYTHONPATH. A distribution's metadata may lag the source. Keep packaging, public release and development-tree testing distinct. Avoid global installs for a local comparison.

## Choose a regression test

- State, identity, lifecycle and teardown → test_component, test_functional, test_fiber_identity, test_lifecycle, test_store, test_render_recovery, test_stress.
- Callbacks, forms, refs, overrides and resets → test_access, test_local_refs, test_dynamic_rendering, test_runtime_edges, native_streamlit.
- Router, context, session and configuration → test_app, test_context_managers, test_apis, native_streamlit.
- Widget forwarding, styling and integration → test_elements, test_factory, test_style, test_streamlit_contract, test_examples_runner.
- In the library, tests/conftest.py replaces Streamlit before import. Native checks run in a fresh interpreter via tests/native_streamlit.py. Use `python -m pytest -q` and the lint commands in .github/workflows/ci.yml. Check minimum and current Streamlit when changing signatures or relying on newer capabilities.
- In apps, use pytest for pure data behavior, AppTest for reruns, forms and page changes, and a real browser for frontend events, focus, layout, iframe themes and visual state. Assert the displayed result across reruns and check exceptions. Keep credentials, accounts and databases isolated from test fixtures.

## Debugging order

1. Trace the parent path, key and node type. Verify that a new Python instance reattaches to the intended fiber. For swapped types, check subtree teardown, ref rebinding and retired native keys.
2. Trace the callback before the next script run. Inspect raw widget output versus normalized element state, captured arguments, form siblings and the rerun scope.
3. Inspect the active branch and cleanup. Read core/base.py for reconciliation and hooks, core/store.py for cycle completion, core/context.py for ContextVar scopes and snapshots, core/_session.py for session ownership, core/access.py for native keys. Context stacks are execution-local. Persistent state belongs to the correct session. Avoid new module-global per-user data.
4. For parallel or scoped execution, check ownership of descendant cleanup, parent context restoration, effect ordering, exceptions and repeated renders. Confirm siblings and other sessions remain untouched. Reproduce in a minimal tree before changing the runtime.
