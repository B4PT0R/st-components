"""Fiber store, component registry, shared state, and render cycle management.

This module owns the persistent fiber tree (in session_state), the ephemeral
component registry (in process memory, per-session), and the render cycle
bookkeeping (begin/end, stale-fiber cleanup, lifecycle callbacks).

Public:
    fibers() — the live Fibers dict for the current session.
    shared_states() / declare_shared_state / get_shared_state / clear_shared_state
    begin_render_cycle() / end_render_cycle() — render cycle boundaries.

Internal:
    register_component / resolve_component / unregister_component — registry ops.
    track_rendered_fiber / mark_subtree_keep_alive — fiber lifecycle tracking.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from threading import Event, Lock

from modict import Path

from . import _session as ss
from .errors import RenderError, SharedStateError, StcTypeError
from .models import ElementFiber, Fibers, SharedStates, State


# The registry must survive reruns for unmount hooks, but must not outlive the
# session. Keep live instances separate from the serializable fiber records.
def _component_registry():
    return ss.get_or_init(ss.COMPONENTS, dict)


def register_component(component_id, component):
    _component_registry()[component_id] = component


def resolve_component(component_id):
    return _component_registry().get(component_id) if component_id else None


def unregister_component(component_id):
    if component_id is not None:
        _component_registry().pop(component_id, None)


# ── Shared state ─────────────────────────────────────────────────────────────

def shared_states() -> SharedStates:
    return ss.get_or_init(ss.SHARED_STATES, SharedStates)


def _shared_state_instance(spec):
    """Coerce *spec* (State class or instance) to a State instance."""
    if isinstance(spec, State):
        return spec
    if isinstance(spec, type) and issubclass(spec, State):
        return spec()
    raise StcTypeError(
        f"Shared state spec must be a State instance or a State subclass, "
        f"got {type(spec).__name__!r}. "
        f"Pass a State subclass (e.g. MyState) or an instance (e.g. MyState())."
    )


def declare_shared_state(namespace, spec):
    if not isinstance(namespace, str):
        raise StcTypeError(
            f"Shared state namespace must be a str, got {type(namespace).__name__!r}."
        )
    store = shared_states()
    if namespace not in store:
        store[namespace] = _shared_state_instance(spec)
    return store[namespace]


def get_shared_state(namespace, /):
    store = shared_states()
    if namespace not in store:
        raise SharedStateError(
            f"Shared state {namespace!r} is not declared. "
            f"Declare it first with app.create_shared_state({namespace!r}, MyState)."
        )
    return store[namespace]


def clear_shared_state(namespace=None):
    store = shared_states()
    if namespace is None:
        store.clear()
        return
    if namespace in store:
        del store[namespace]


# ── Fibers ───────────────────────────────────────────────────────────────────

def fibers() -> Fibers:
    """Resolve the current session on every access, including pre-render callbacks."""
    return ss.get_or_init(ss.FIBERS, Fibers)


class _RenderCycle:
    """One render cycle, shared by Streamlit's copied worker contexts."""

    def __init__(self):
        self.lock = Lock()
        self.rendered: set[str] = set()
        self.pending: list[Event] = []

    def wait(self):
        # A running worker can dispatch nested fragments before it finishes.
        # Don't join Streamlit's executor: that would shut it down for the app.
        while True:
            with self.lock:
                if not self.pending:
                    return
                done = self.pending.pop()
            while not done.wait(timeout=0.1):
                # Session access is a Streamlit yield point for stop/rerun.
                ss.has(ss.FIBERS)


_cycle: ContextVar[_RenderCycle | None] = ContextVar("stc_cycle", default=None)


def register_parallel_fragment() -> Event | None:
    cycle = _cycle.get()
    if cycle is None:
        return None
    done = Event()
    with cycle.lock:
        cycle.pending.append(done)
    return done


def track_rendered_fiber(fiber_key):
    cycle = _cycle.get()
    if cycle is not None:
        with cycle.lock:
            if fiber_key in cycle.rendered:
                raise RenderError(f"Duplicate path {fiber_key!r} in one render. Give siblings distinct keys.")
            cycle.rendered.add(fiber_key)


def mount_fiber(path, fiber):
    tree = fibers()
    cycle = _cycle.get()
    if cycle is None:
        tree[path] = fiber
    else:
        with cycle.lock:
            tree[path] = fiber


def mark_subtree_keep_alive(prefix):
    tree = fibers()
    cycle = _cycle.get()
    if cycle is not None:
        with cycle.lock:
            entries = list(tree.items())
    else:
        entries = tree.items()
    parent = Path(prefix)
    for key, fiber in entries:
        if Path(key).starts_with(parent):
            fiber.keep_alive = True


# ── Render cycle ─────────────────────────────────────────────────────────────

def begin_render_cycle():
    """Prepare a new render cycle.

    Resets the transient render context, clears keep_alive flags, and starts
    tracking which fibers are rendered.  Change detection uses
    ``fiber.previous_state`` directly — no upfront deepcopy needed.
    """
    from .context import _reset_runtime_context

    _reset_runtime_context()

    # Prepare fiber tracking
    for fiber in fibers().values():
        fiber.keep_alive = False
    _component_registry()
    _cycle.set(_RenderCycle())


@contextmanager
def fragment_render_cycle(path):
    """A widget rerun owns only its fragment's descendants.

    During a full run (including copied worker contexts) or nested rendering,
    the surrounding cycle already handles effects and stale-fiber cleanup.
    """
    if _cycle.get() is not None:
        yield
        return
    prefix = Path(path)
    for key, fiber in fibers().items():
        if prefix.is_ancestor_of(Path(key), strict=True):
            fiber.keep_alive = False
    _cycle.set(_RenderCycle())
    try:
        yield
    finally:
        end_render_cycle(prefix=prefix)


def _cleanup_effect_slots(hooks):
    """Run and clear cleanup callbacks for all effect hooks.

    All cleanups run even if one raises — the first exception is re-raised
    after all cleanups have been attempted.
    """
    first_error = None
    for slot in hooks:
        if slot.kind == "effect" and slot.cleanup is not None:
            try:
                slot.cleanup()
            except Exception as exc:
                if first_error is None:
                    first_error = exc
            slot.cleanup = None
    if first_error is not None:
        raise first_error


def unmount_fiber(path, component=None):
    """Release hook resources and detach the node, even on cleanup errors."""
    tree = fibers()
    fiber = tree[path]
    if component is None:
        component = resolve_component(fiber.component_id)
    try:
        try:
            _cleanup_effect_slots(fiber.hooks)
        finally:
            if component is not None:
                component.component_did_unmount()
    finally:
        unregister_component(fiber.component_id)
        cycle = _cycle.get()
        if cycle is None:
            del tree[path]
        else:
            with cycle.lock:
                del tree[path]


def reconcile_node(path, node_type):
    """Unmount an incompatible subtree before binding the replacement's refs."""
    tree = fibers()
    existing = tree.get(path)
    if existing is None or existing.node_type == node_type:
        return

    from .access import retire_widget_key

    # Snapshot before callbacks. Never hold the cycle lock across user code.
    cycle = _cycle.get()
    if cycle is None:
        keys = list(tree)
    else:
        with cycle.lock:
            keys = list(tree)
    prefix = Path(path)
    subtree = [key for key in keys if Path(key).starts_with(prefix)]
    first_error = None
    for key in sorted(subtree, key=lambda k: len(Path(k)), reverse=True):
        fiber = tree.get(key)
        if fiber is None:
            continue
        try:
            unmount_fiber(key)
        except Exception as exc:
            if first_error is None:
                first_error = exc
        finally:
            if isinstance(fiber, ElementFiber):
                retire_widget_key(key)
    if first_error is not None:
        raise first_error


def _unmount_stale_fibers(rendered_fibers, prefix):
    """Remove fibers that were not rendered (unless keep_alive).

    Robust: processes all stale fibers even if individual cleanups raise.
    The first error is re-raised after all fibers have been processed.
    """
    all_fibers = fibers()
    stale_keys = [
        k for k in all_fibers if k not in rendered_fibers
        and (prefix is None or prefix.is_ancestor_of(Path(k), strict=True))
    ]
    first_error = None
    for fiber_key in stale_keys:
        fiber = all_fibers.get(fiber_key)
        if fiber is None or fiber.keep_alive:
            continue
        try:
            unmount_fiber(fiber_key)
        except Exception as exc:
            if first_error is None:
                first_error = exc
    if first_error is not None:
        raise first_error


def end_render_cycle(*, prefix=None):
    """Finalize a render cycle: unmount stale fibers, run lifecycle hooks, flush effects.

    Robust: each phase completes fully even if individual callbacks raise.
    Errors are collected and the first is re-raised after all work is done.
    """
    cycle = _cycle.get()
    if cycle is None:
        return
    try:
        cycle.wait()
    finally:
        _cycle.set(None)
    rendered_fibers = cycle.rendered
    all_fibers = fibers()
    first_error = None

    # 1. Unmount stale fibers
    try:
        _unmount_stale_fibers(rendered_fibers, prefix)
    except Exception as exc:
        if first_error is None:
            first_error = exc

    # 2. Notify updated components & flush effects, then snapshot state.
    for fiber_key in rendered_fibers:
        fiber = all_fibers.get(fiber_key)
        if fiber is None or isinstance(fiber, ElementFiber):
            continue

        component = resolve_component(fiber.component_id)
        if component is not None:
            if component._render_failed:
                continue
            try:
                if fiber.previous_state is not None and fiber.state != fiber.previous_state:
                    component.component_did_update(fiber.previous_state)
            except Exception as exc:
                if first_error is None:
                    first_error = exc

            # A failed update must not leave the previous effect subscribed.
            try:
                component._flush_hook_effects()
            except Exception as exc:
                if first_error is None:
                    first_error = exc

        try:
            fiber.previous_state = deepcopy(fiber.state)
        except Exception as exc:
            if first_error is None:
                first_error = exc

    if first_error is not None:
        raise first_error
