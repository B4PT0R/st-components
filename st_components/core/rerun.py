"""
Scoped rerun control for st-components apps.

Each scoped fragment maintains its own independent rerun timeline.
``rerun()`` and ``wait()`` automatically target the **current scope**
(read from the context stack via ``rerun_scope``).  Scoped fragments
call ``check_rerun()`` at the end of their own render, and ``App.render()``
calls it for the app scope.

::

    # Inside a scoped fragment:
    rerun(wait=1)       # reruns THIS fragment after 1s
    wait(0.5)           # delays THIS fragment's next rerun

    # Outside any fragment:
    rerun(wait=2)       # reruns the full app after 2s

    # Explicit scope override:
    rerun(scope="app")  # always targets app, even inside a fragment
"""
import time

import streamlit as st

from . import _session as ss


def _key(scope):
    return f"_stc.rerun.{scope}"


def _current_scope():
    """Return the rerun scope from context, or ``'app'``."""
    from .context import ctx as _ctx
    return _ctx.current("rerun_scope", "app")


def _st_rerun(scope):
    """A full app run cannot request a fragment-only rerun."""
    ss.delete(_key(scope))
    if scope == "app":
        return st.rerun()
    try:
        return st.rerun(scope="fragment")
    except st.errors.StreamlitAPIException:
        return st.rerun()


def _merge(scope, delay, requested):
    """The latest deadline wins. A wait alone never requests a rerun."""
    key = _key(scope)
    pending = ss.get(key) or {}
    deadline = time.monotonic() + delay
    ss.put(key, {
        "deadline": max(deadline, pending.get("deadline", deadline)),
        "requested": requested or pending.get("requested", False),
    })


# ── Public API ───────────────────────────────────────────────────────────────

def rerun(scope=None, wait=True):
    """Request a scoped rerun with optional delay.

    *scope* defaults to the current rerun scope from the context stack:
    inside a scoped ``fragment``, that's the fragment; otherwise the app.

    ::

        rerun()                     # current scope, ASAP
        rerun(wait=1.5)             # current scope, after 1.5s
        rerun(scope="app")          # force app scope
        rerun(wait=False)           # immediate hard rerun
    """
    if scope is None:
        scope = _current_scope()

    if wait is False:
        return _st_rerun(scope)

    _merge(scope, 0.0 if wait is True else float(wait), requested=True)


def wait(delay=True, scope=None):
    """Request a minimum delay before the next rerun of the current scope.

    ::

        st.toast("Saved!")
        wait(1.5)           # current scope gets 1.5s
    """
    if scope is None:
        scope = _current_scope()

    if delay is False:
        pending = ss.get(_key(scope))
        if pending and pending.get("requested"):
            _st_rerun(scope)
        return

    if delay is True or delay == 0:
        return

    _merge(scope, float(delay), requested=False)


def check_rerun(scope=None):
    """Execute a pending rerun for *scope* if requested.

    Each scoped fragment calls this at the end of its own render.
    ``App.render()`` calls it for the app scope.

    """
    if scope is None:
        scope = _current_scope()

    pending = ss.get(_key(scope))
    if not pending:
        return

    if pending.get("requested"):
        remaining = pending["deadline"] - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        _st_rerun(scope)
    else:
        ss.delete(_key(scope))
