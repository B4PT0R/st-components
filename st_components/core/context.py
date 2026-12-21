"""
Centralized render context — ContextOrchestrator + Context modict.

The :class:`Context` modict defines the schema, types, defaults, and stores
the actual stacks.  The :class:`ContextOrchestrator` wraps it with push/pop/
current helpers scoped to the current execution.

The modict config on Context controls admissibility of keys:

- Default / ``extra="allow"`` → dynamic stacks accepted
- ``extra="forbid"`` → only declared fields are valid in set_context
- ``extra="ignore"`` → unknown keys silently dropped

Fields are typed as ``list[T]`` — they ARE the stacks.  Defaults set the
initial state on ``reset()``::

    class Context(modict):
        key: list[str] = modict.factory(list)                          # empty
        callback: list[CallbackState] = modict.factory(lambda: [CallbackState()])  # one default
"""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

from modict import Path, modict

from .paths import fiber_key


# ── Data models ──────────────────────────────────────────────────────────────

class CallbackState(modict):
    """Callback context: element path and widget key active during a widget callback."""
    element_path: str | None = None
    widget_key: str | None = None


class Context(modict):
    """Render context schema and storage.

    Each field is a **stack** (list).  The orchestrator pushes/pops values
    onto these lists.  Type annotations document what each stack holds.
    Factories set the initial state on ``reset()``.

    The modict ``_config`` controls whether unknown keys are accepted::

        class StrictContext(Context):
            _config = modict.config(default_required="never", extra="forbid")
            # only declared fields are valid in set_context()
    """
    # Components and provider values must retain their identity across scopes.
    _config = modict.config(default_required="never", auto_convert=False)

    key: list = modict.factory(list)
    component: list = modict.factory(list)
    callback: list[CallbackState] = modict.factory(lambda: [CallbackState()])
    page: list = modict.factory(list)


class CurrentContext(modict):
    """Read-only snapshot of the active context.

    Every stack appears as an attribute holding its top value::

        c = get_context()
        c.key          # "panel"
        c.component    # <Panel …>
        c.key_stack    # ["app", "dashboard", "panel"]
        c.element_path # "app.dashboard.panel"
    """
    _config = modict.config(default_required="never")


# ── Orchestrator ─────────────────────────────────────────────────────────────

class ContextOrchestrator:
    """Wraps a :class:`Context` modict with push/pop/current operations.

    Each execution owns its stacks. Copied contexts inherit the active values
    until a write replaces a stack, keeping component identities intact.
    On ``reset()``, a fresh Context is created from the class defaults.

    Parameters
    ----------
    context_class : type[Context]
        The modict class to use as schema and storage.
    """

    __slots__ = ("_active", "_cls")

    def __init__(self, context_class=Context):
        self._cls = context_class
        self._active: ContextVar[Context | None] = ContextVar("stc_context", default=None)

    def _context(self) -> Context:
        current = self._active.get()
        if current is None:
            current = self._cls()
            self._active.set(current)
        return current

    def reset(self):
        """Start a fresh render with schema defaults in this execution only."""
        self._active.set(self._cls())

    def push(self, name: str, value):
        self.replace(name, [*self._context().get(name, []), value])

    def pop(self, name: str):
        stack = self._context().get(name)
        if not stack:
            return None
        self.replace(name, stack[:-1])
        return stack[-1]

    def current(self, name: str, default=None):
        stack = self._context().get(name)
        return stack[-1] if stack else default

    def replace(self, name: str, values: list) -> list:
        current = self._context()
        updated = current.copy()
        updated[name] = list(values)
        self._active.set(updated)
        return list(current.get(name, []))

    def stack(self, name: str) -> list:
        """Return a snapshot so callers cannot mutate an inherited stack."""
        return list(self._context().get(name, []))

    @contextmanager
    def scope(self, values, keys=None):
        # copy_context() shares values by reference. Never mutate inherited lists.
        updated = self._context().copy()
        if keys is not None:
            updated["key"] = list(keys)
        for name, value in values.items():
            updated[name] = [*updated.get(name, []), value]
        token = self._active.set(updated)
        try:
            yield
        finally:
            self._active.reset(token)

    def bind(self, fn):
        """Restore the parent stacks when Streamlit invokes a fragment later."""
        parent = self._context()

        @wraps(fn)
        def bound(*args, **kwargs):
            token = self._active.set(parent)
            try:
                return fn(*args, **kwargs)
            finally:
                self._active.reset(token)

        return bound

    def snapshot(self) -> dict[str, object]:
        """Return ``{name: top_value}`` for every non-empty named stack.

        Internal stacks (context provider values keyed by ``context:*``)
        are excluded — use :func:`get_context_value` to read those.
        """
        return {
            name: stack[-1]
            for name, stack in self._context().items()
            if isinstance(stack, list) and stack and not name.startswith("context:")
        }


# ── Module-level singleton ───────────────────────────────────────────────────

ctx = ContextOrchestrator(context_class=Context)


def _reset_runtime_context():
    """Reset all context stacks.  Called by ``begin_render_cycle()``."""
    ctx.reset()


# ── Public API ───────────────────────────────────────────────────────────────

@contextmanager
def set_context(**kwargs):
    """Push values onto named context stacks for the duration of the block.

    - ``key``  — pushed onto the key stack.
    - ``keys`` — **replaces** the entire key stack (restored on exit).
    - Any other name — pushed onto the corresponding stack.

    Admissibility of keys is governed by the Context modict's config
    (``extra="forbid"`` rejects unknown keys, default accepts them).

    ``callback`` dicts are auto-wrapped in :class:`CallbackState`.
    """
    keys = kwargs.pop("keys", None)
    if isinstance(kwargs.get("callback"), dict) and not isinstance(kwargs["callback"], CallbackState):
        kwargs["callback"] = CallbackState(kwargs["callback"])
    with ctx.scope(kwargs, keys):
        yield


def get_context() -> CurrentContext:
    """Return a snapshot of all active context stacks."""
    snap = ctx.snapshot()
    key_stack = ctx.stack("key")
    callback = snap.get("callback")
    snap["key_stack"] = key_stack
    snap["element_path"] = (
        fiber_key(Path(key_stack)) if key_stack
        else (callback.element_path if isinstance(callback, CallbackState) else None)
    )
    return CurrentContext(snap)


# ── Context value scopes (ContextData providers) ─────────────────────────────
# Provider values are just named stacks keyed by context._id — same mechanism.

@contextmanager
def context_value_scope(context, value):
    """Push a provider value onto the context's stack."""
    with ctx.scope({context._id: value}):
        yield value


def get_context_value(context):
    """Return the nearest provider's value, or the context's default."""
    return ctx.current(context._id, context.default)


# ── Query helpers ────────────────────────────────────────────────────────────

def get_key_stack():
    """Return a copy of the current key stack (list of ancestor keys)."""
    return ctx.stack("key")


def get_active_page_namespace():
    """Return the active Page namespace, or ``None`` outside a page."""
    return ctx.current("page")


def get_rendering_component():
    """Return the Component/Element currently being rendered, or ``None``."""
    return ctx.current("component")


def get_element_path():
    """Return the element path from the key stack, or from the callback context."""
    stack = ctx.stack("key")
    if stack:
        return fiber_key(Path(stack))
    cb = ctx.current("callback")
    return cb.element_path if isinstance(cb, CallbackState) else None


def KEY(key):
    """Build the full fiber path by appending *key* to the current stack."""
    return fiber_key(Path((*ctx.stack("key"), key)))


def reset_context_runtime():
    """Public alias for ``_reset_runtime_context()``."""
    _reset_runtime_context()
