"""Component and Element base classes — the core of the rendering engine.

Public:
    Component — stateful node, returns children from render().
    Element — terminal node, calls st.* imperatively in render().
    render(obj) — render any object into the Streamlit output.
    render_to_element(obj) — resolve a Component chain down to an Element.

Internal:
    Anchor — invisible Element holding a Component's children.
    Value — wraps a plain Python value as an Element.
    _as_tuple, _auto_key_children — child normalization helpers.
"""
import itertools
from contextlib import contextmanager
from copy import deepcopy

from modict import MISSING

from . import _bridge, _session as ss
from .errors import (
    AlreadyMountedError,
    ComponentDefinitionError,
    HookOrderError,
    LifecycleError,
    NotMountedError,
    RenderDepthError,
    RenderError,
    StcTypeError,
)
from .context import KEY, ctx, set_context
from .models import ElementFiber, ElementState, Fiber, HookSlot, Props, State
from .refs import bind_ref, validate_key
from .store import (
    fibers, mount_fiber, reconcile_node, register_component, track_rendered_fiber, unmount_fiber, unregister_component,
)

_component_counter = itertools.count()


def _as_tuple(value):
    """Coerce *value* to a tuple (no-op if already one)."""
    return value if isinstance(value, tuple) else (value,)


def _auto_key_children(children):
    """Assign ``{classname}_{index}`` keys to children that have no explicit key.

    For a single child, the index suffix is omitted (just the class name).
    """
    solo = len(children) == 1
    for i, child in enumerate(children):
        if isinstance(child, Component) and child.props.key is None:
            child.props["key"] = type(child).__name__ if solo else f"{type(child).__name__}_{i}"


_MAX_RENDER_DEPTH = 64


def render_to_element(obj, index=0, _depth=0):
    """Recursively resolve *obj* to an Element (through Component.render() chains)."""
    if isinstance(obj, Element):
        return obj
    if isinstance(obj, Component):
        if _depth >= _MAX_RENDER_DEPTH:
            raise RenderDepthError(
                f"Component render chain exceeded {_MAX_RENDER_DEPTH} levels — "
                f"likely an infinite loop in {type(obj).__name__}.render(). "
                f"Check that render() does not unconditionally return a new instance of the same Component."
            )
        return render_to_element(obj.render(), index, _depth + 1)
    return Value(key=f"value_{index}", value=obj)


def _resolve_children(result):
    """Skip empty results without shifting the keys of later siblings."""
    if result is None:
        return []
    children = _as_tuple(result)
    _auto_key_children(children)
    return [render_to_element(child, index) for index, child in enumerate(children) if child is not None]


def render(obj):
    """Render *obj* into the Streamlit output.

    - **Element** → calls ``obj.render()`` (imperative widget output).
    - **Component** → resolves to an Element, then renders it.
    - **Other** (str, number, etc.) → passed to ``st.write()``.
    - **None** → no-op.
    """
    if isinstance(obj, Element):
        return obj.render()
    if isinstance(obj, Component):
        return render_to_element(obj).render()
    if obj is not None:
        _bridge.write(obj)


class Component:
    """Base class for stateful UI building blocks.

    Subclass and implement :meth:`render` to return child Components or
    Elements.  State persists across Streamlit reruns via the fiber system.

    Define an inner ``State`` subclass for typed state with defaults::

        class Counter(Component):
            class CounterState(State):
                count: int = 0

            def render(self):
                self.state.count += 1
                return text(key="t")(str(self.state.count))

    Define an inner ``Props`` subclass for typed, validated props::

        class Card(Component):
            class CardProps(Props):
                title: str = "Untitled"
                bordered: bool = True

    Lifecycle hooks: :meth:`component_did_mount`, :meth:`component_did_update`,
    :meth:`component_did_unmount`.

    For scoped re-rendering (Streamlit fragments), wrap the subtree in a
    ``fragment(scoped=True)`` element instead of annotating the component::

        from st_components.elements import fragment

        class Live(Component):
            def render(self):
                return fragment(key="f", scoped=True, run_every="5s")(
                    my_chart, my_controls,
                )
    """

    def __init_subclass__(cls, **kwargs):
        """Auto-detect inner State/Props subclasses and register them on the class."""
        super().__init_subclass__(**kwargs)
        for attr in list(vars(cls).values()):
            if isinstance(attr, type):
                if issubclass(attr, State) and attr is not State:
                    cls.__initial_state_class__ = attr
                elif issubclass(attr, Props) and attr is not Props:
                    cls.__props_class__ = attr

    _parent_props: Props | None = None

    def __init__(self, *children, **props):
        props_cls = getattr(type(self), "__props_class__", Props)
        self.props = props_cls(props)
        if self.props.key is not None:
            validate_key(self.props.key)
        if children:
            self.props.children = list(children)
            _auto_key_children(self.props.children)
        self._state = None  # created lazily by _ensure_initial_state()
        self._component_id = f"{type(self).__name__}:{next(_component_counter)}"
        # Streamlit re-executes class definitions. Object identity would remount
        # every script-defined class, even when the declaration is unchanged.
        kind = "element" if isinstance(self, Element) else "component"
        self._node_type = f"{kind}:{type(self).__module__}.{type(self).__qualname__}"
        self._fiber_key = None
        self._hook_index = 0
        self._pending_hook_effects = {}
        self._pending_previous = []
        self._render_failed = False
        self._decorate_render()

    def _ensure_initial_state(self):
        """Lazily create the initial state object.  Skipped when the component
        will re-attach to an existing fiber (the common case on re-render)."""
        if self._state is None:
            self._state = self._state_for_mount()
        return self._state

    def _state_for_mount(self):
        """Keep constructor defaults separate from live state on a later remount."""
        if self._state is None:
            initial_cls = getattr(type(self), "__initial_state_class__", State)
            return initial_cls()
        return deepcopy(self._state)

    @property
    def is_mounted(self):
        return self.fiber is not None

    def component_did_mount(self):
        """Called once after the component's fiber is first created."""

    def component_did_unmount(self):
        """Called when the component is removed from the tree."""

    def component_did_update(self, prev_state):
        """Called after a render cycle where ``self.state`` differs from *prev_state*."""

    def mount(self):
        """Create a fiber for this component and register it in the store."""
        if self.is_mounted:
            raise AlreadyMountedError(
                f"Cannot mount {type(self).__name__} (key={self.key!r}) — it is already mounted at {self._fiber_key!r}."
            )
        register_component(self._component_id, self)
        fiber = Fiber(
            node_type=self._node_type,
            state=self._state_for_mount(),
            component_id=self._component_id,
        )
        mount_fiber(self._fiber_key, fiber)
        self.component_did_mount()

    def unmount(self):
        """Remove the fiber and unregister from the component store."""
        if not self.is_mounted:
            raise NotMountedError(
                f"Cannot unmount {type(self).__name__} (key={self.key!r}) — it is not currently mounted."
            )
        unmount_fiber(self._fiber_key, self)

    @property
    def fiber(self):
        fiber = fibers().get(self._fiber_key) if self._fiber_key else None
        return fiber if fiber is not None and fiber.node_type == self._node_type else None

    @property
    def key(self):
        return self.props.key

    @key.setter
    def key(self, value):
        raise LifecycleError(
            f"Cannot set key on a live {type(self).__name__} instance. "
            f"Pass it as a prop during init: {type(self).__name__}(key={value!r})."
        )

    @property
    def children(self):
        return self.props.children

    @children.setter
    def children(self, value):
        self.props.children = list(value)
        if self._parent_props is not None:
            self._parent_props.children = self.props.children

    def _make_state(self, data):
        """Coerce *data* to the component's State class (dict or State instance)."""
        cls = getattr(type(self), "__initial_state_class__", State)
        if isinstance(data, cls):
            return data
        if isinstance(data, dict):
            return cls(**data)
        raise StcTypeError(
            f"Cannot assign {type(data).__name__!r} to {type(self).__name__}.state — "
            f"expected a dict or {cls.__name__} instance."
        )

    @property
    def state(self):
        if self.is_mounted:
            return self.fiber.state
        return self._ensure_initial_state()

    @state.setter
    def state(self, value):
        if not self.is_mounted:
            self._state = self._make_state(value)

    def set_state(self, other=None, /, **kwargs):
        """Update component state.

        Accepts a dict/State as positional arg (replaces state) and/or
        keyword args (merged into current state).
        """
        if other is not None:
            new = self._make_state(other)
            if self.is_mounted:
                self.fiber.state = new
            else:
                self._state = new
        self.state.update(**kwargs)

    @property
    def ref(self):
        """Ref to this component — chain with attribute or item access to reach children.

        ::

            self.ref                          # Ref to this component
            self.ref.panel.results            # Ref to a child (attribute nav)
            self.ref["panel"]["results"]      # same via __getitem__

            self.ref.panel.results("new children")
            self.ref.panel.results(color="blue")("child_a")
            self.ref.panel.results.reset()
            self.ref.parent                   # Ref to parent component
        """
        from .refs import Ref
        return Ref._from_path(self._fiber_key)

    def get_ref(self, path):
        """Return a :class:`Ref` to a child node by relative path.

        *path* is **relative to this component's fiber**::

            self.get_ref("panel.results")("new children")
            self.get_ref("panel.results").reset()
        """
        ref = self.ref
        for segment in path.split("."):
            ref = ref[segment]
        return ref

    @property
    def parent(self):
        """Ref to the parent node in the tree, or ``None`` for the root."""
        return self.ref.parent

    @property
    def root(self):
        """Ref to the root App node — equivalent to ``get_app()`` as a Ref."""
        from .refs import Ref
        return Ref._from_path("app")

    def sync_state(self, state_key):
        """Return a callback ``fn(value)`` that writes *value* into ``self.state[state_key]``.

        Useful for binding a widget's ``on_change`` directly to a state field::

            text_input(key="name", on_change=self.sync_state("name"))("Name")
        """
        def sync(value):
            self.state.update(**{state_key: value})
        return sync

    @contextmanager
    def _hook_cycle(self):
        """Freeze hook order only after a complete render, including zero hooks."""
        self._hook_index = 0
        self._pending_hook_effects.clear()
        self._render_failed = True
        fiber = self.fiber
        try:
            yield
            if self._hook_index != len(fiber.hooks):
                self._hook_count_error(len(fiber.hooks))
            for ref, value in self._pending_previous:
                ref.current = value
            fiber.hooks_committed = True
            self._render_failed = False
        finally:
            self._pending_previous.clear()
            if self._render_failed:
                self._pending_hook_effects.clear()
                if not fiber.hooks_committed:
                    fiber.hooks.clear()

    def _hook_count_error(self, expected):
        raise HookOrderError(
            f"Hook count changed for {type(self).__name__}: "
            f"expected {expected} hooks, got {self._hook_index}. "
            "Hooks must be called in the same order and quantity on every render."
        )

    def _claim_hook_slot(self, kind):
        """Return (index, HookSlot) for the next hook call, validating order."""
        if not self.is_mounted:
            raise HookOrderError(
                f"Hooks require a mounted Component or Element — "
                f"{type(self).__name__} (key={self.key!r}) is not mounted. "
                f"Ensure the component has been rendered before calling hooks."
            )

        hooks = self.fiber.hooks
        index = self._hook_index
        self._hook_index += 1

        if index == len(hooks):
            if self.fiber.hooks_committed:
                self._hook_count_error(len(hooks))
            slot = HookSlot(kind=kind)
            hooks.append(slot)
            return index, slot

        slot = hooks[index]
        if slot.kind != kind:
            raise HookOrderError(
                f"Hook order changed for {type(self).__name__} at slot {index}: "
                f"expected {slot.kind!r}, got {kind!r}. "
                f"Hooks must be called in the same order on every render — "
                f"do not place hooks inside conditions or loops."
            )
        return index, slot

    def _use_hook_slot(self, kind):
        """Shorthand: claim a slot and return just the HookSlot."""
        _, slot = self._claim_hook_slot(kind)
        return slot

    def _queue_hook_effect(self, index, effect, deps):
        self._pending_hook_effects[index] = (effect, deps)

    def _flush_hook_effects(self):
        """Run independent effects even if a sibling fails. Retry failed slots next render."""
        if not self._pending_hook_effects or not self.is_mounted:
            return
        pending, self._pending_hook_effects = self._pending_hook_effects, {}
        first_error = None
        for index, (effect, deps) in pending.items():
            slot = self.fiber.hooks[index]
            previous_cleanup = slot.cleanup
            slot.cleanup = None
            slot.initialized = False
            try:
                if previous_cleanup is not None:
                    previous_cleanup()
                cleanup = effect()
                if cleanup is not None and not callable(cleanup):
                    raise StcTypeError(
                        f"use_effect() cleanup must be callable or None, got {type(cleanup).__name__!r}."
                    )
                slot.cleanup = cleanup
                slot.deps = deps
                slot.initialized = True
            except Exception as exc:
                if first_error is None:
                    first_error = exc
        if first_error is not None:
            raise first_error

    def __repr__(self):
        cls = type(self).__name__
        path = self._fiber_key or self.props.key or "(auto)"
        mounted = "mounted" if self.is_mounted else "unmounted"
        return f"<{cls} key={path!r} {mounted}>"

    def __getitem__(self, key):
        """Navigate to a child node: ``self["panel"]["results"]``."""
        return self.ref[key]

    def __getattr__(self, name):
        """Navigate to a child node: ``self.panel.results``.

        Only triggered for names not found on the instance or class —
        normal attributes (props, state, children, etc.) are unaffected.
        """
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self.ref[name]
        except RuntimeError:
            raise AttributeError(name)

    def __call__(self, *children):
        self.children = children
        _auto_key_children(self.props.children)
        return self

    def _decorate_render(self):
        """Wrap the user's render() with lifecycle management (fiber, context, hooks)."""
        if not hasattr(self.render, "_decorated"):
            self.render = self._render_decorator(self.render)

    def _apply_overrides(self):
        """Apply fiber overrides (from callbacks) to this instance's props."""
        if self._parent_props is not None:
            self.props, self._parent_props = self._parent_props, None
        overrides = self.fiber.overrides if self.fiber else None
        if overrides is None:
            return
        self._parent_props = self.props
        self.props = self.props.copy()
        props_ov = overrides.get("props")
        if props_ov:
            self.props.update(props_ov)
        children_ov = overrides.get("children")
        if children_ov is not None:
            self.props.children = list(children_ov)
            _auto_key_children(self.props.children)

    def _prepare_fiber(self, path):
        """Reconcile the path before mounting, attaching refs or reading overrides."""
        track_rendered_fiber(path)
        reconcile_node(path, self._node_type)
        self._fiber_key = path
        element = isinstance(self, Element)
        bind_ref(self, path, "element" if element else "component")
        fiber = self.fiber
        if fiber is None:
            self.mount()
        elif element:
            from .access import widget_key
            fiber.widget_key = widget_key(path)
        else:
            if fiber.component_id != self._component_id:
                unregister_component(fiber.component_id)
                fiber.component_id = self._component_id
            register_component(self._component_id, self)
        self._apply_overrides()

    def _render_component_body(self, render_func):
        """Mount or reattach, run hooks, then resolve children to Elements."""
        _auto_key_children([self])
        self._prepare_fiber(KEY(self.key))
        with set_context(key=self.key, component=self), self._hook_cycle():
            return Anchor(key=self.key)(*_resolve_children(render_func()))

    def _render_decorator(self, render_func):
        """Build the decorated render function for Component (fiber + context + hooks)."""
        def decorated():
            return self._render_component_body(render_func)

        decorated._decorated = True
        return decorated

    def render(self):
        """Return child Component(s)/Element(s), a tuple of them, or None."""
        raise ComponentDefinitionError(
            f"{type(self).__name__} must implement a render() method. "
            f"Return child Components/Elements, a tuple of them, or None."
        )


class Element(Component):
    """Terminal node that renders a Streamlit widget imperatively.

    Subclass and implement :meth:`render` — it must return ``None`` and call
    ``st.*`` functions directly.  The widget's current value is exposed as
    ``self.state.output`` (read-only outside render).

    Set ``_default_output_prop`` to a prop name to use that prop as the
    initial output before the widget registers in session_state::

        class my_slider(Element):
            _default_output_prop = "value"

            def __init__(self, *, key, value=0, **kw):
                Element.__init__(self, key=key, value=value, **kw)

            def render(self):
                st.slider("Label", key=widget_key(), value=self.props.value)
    """

    __initial_state_class__ = ElementState
    _default_output_prop = None
    # Props the framework consumes itself — never forward to ``st.*`` calls.
    # Single source of truth: subclasses building their st.* kwargs should
    # use ``self._st_props(*element_specific)`` instead of hand-rolling the
    # exclusion list.  Adding a new framework-managed prop only requires
    # extending this set.
    _FRAMEWORK_PROPS = frozenset({"key", "children", "ref", "style"})
    # ``style=`` slot map.  Each subclass can declare named slots → inner CSS
    # selectors so users target the right inner DOM node without knowing
    # Streamlit's wrapper structure.  Default: empty (top-level CSS props
    # land on the scope wrapper).  See st_components.core.style.
    _slots = {}
    _default_slot = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if "__initial_state_class__" not in vars(cls):
            cls.__initial_state_class__ = getattr(cls.__bases__[0], "__initial_state_class__", ElementState)

        # Auto-extend each Element subclass __init__ with a `style=` kwarg so
        # users can pass inline styles uniformly without each subclass having
        # to declare it. The style dict is stashed on self.props and consumed
        # by _render_decorator (it never reaches the underlying st.* call).
        original_init = vars(cls).get("__init__")
        if original_init is not None and not getattr(original_init, "_style_wrapped", False):
            def wrapped_init(self, *args, style=None, **kw):
                original_init(self, *args, **kw)
                if style is not None:
                    self.props["style"] = style
            wrapped_init._style_wrapped = True
            wrapped_init.__wrapped__ = original_init
            cls.__init__ = wrapped_init

    def __init__(self, **props):
        super().__init__(**props)
        # Elements always need their state (it holds output/handle), but defer
        # to _ensure_initial_state which uses __initial_state_class__ = ElementState

    def _st_props(self, *element_specific):
        """Build the kwargs dict for the underlying ``st.*`` call.

        Filters out framework-managed props (``key``, ``children``, ``ref``,
        ``style``, …) plus any element-specific names the caller already
        consumes positionally or via a custom path (e.g. ``label``, ``body``,
        callback prop names).
        """
        return self.props.exclude(*self._FRAMEWORK_PROPS, *element_specific)

    def get_output(self, raw):
        """Transform the raw session_state value before exposing it as state.output.

        *raw* is ``MISSING`` when the widget has not yet been registered in
        session_state. ``None`` is preserved as a real widget value.

        Subclasses can set ``_default_output_prop`` to a prop name (e.g. ``"value"``)
        instead of overriding this method: the prop value is returned when *raw*
        is ``MISSING``.
        """
        if raw is not MISSING:
            return raw
        if self._default_output_prop is not None:
            return self.props.get(self._default_output_prop)
        return None

    def mount(self):
        """Create an ElementFiber with a widget_key derived from the tree path."""
        if self.is_mounted:
            raise AlreadyMountedError(
                f"Cannot mount {type(self).__name__} (key={self.key!r}) — it is already mounted at {self._fiber_key!r}."
            )
        from .access import widget_key
        fiber = ElementFiber(
            node_type=self._node_type,
            path=self._fiber_key,
            widget_key=widget_key(self._fiber_key),
            state=self._state_for_mount(),
        )
        mount_fiber(self._fiber_key, fiber)

    def _current_output(self):
        """Read the current widget value from session_state and apply get_output()."""
        fiber = self.fiber
        wk = fiber.widget_key if fiber else None
        raw = _bridge.get_widget_value(wk) if wk else None
        return self.get_output(raw)

    def _output_after_render(self):
        """By default, rendering and callbacks both read the current widget state."""
        return self._current_output()

    def _render_decorator(self, render_func):
        def decorated():
            import streamlit as st
            from .style import compile_style, style_scope_key
            _auto_key_children([self])
            element_path = KEY(self.key)
            self._prepare_fiber(element_path)

            # `style` lives in self.props (so fiber overrides can target it)
            # but is filtered out by ``_st_props`` / ``widget_props`` before
            # the kwargs reach the st.* call.
            style = self.props.get("style")

            def _run():
                with self._hook_cycle():
                    result = render_func()
                    if result is not None:
                        raise RenderError(
                            f"{type(self).__name__}.render() must return None, got {type(result).__name__!r}. "
                            "Elements render imperatively via st.* calls."
                        )
                self._flush_hook_effects()
                # Defensive: re-enter _writable around the final output assignment.
                # The outer with block already un-froze state, but render_func()
                # may have replaced self.fiber.state (e.g. via set_state from a
                # hook effect, or through a fiber-override mechanism), in which
                # case the new instance is freshly frozen.
                with self.state._writable():
                    self.state.output = self._output_after_render()
                fields = ctx.current("form_fields")
                if fields is not None and ss.has(self.fiber.widget_key):
                    fields.append(self)

            with set_context(key=self.key, component=self):
                with self.state._writable():
                    if style:
                        scope = style_scope_key(element_path)
                        css = compile_style(
                            style,
                            f".st-key-{scope}",
                            slots=type(self)._slots,
                            default_slot=type(self)._default_slot,
                        )
                        with st.container(key=scope):
                            st.html(f"<style>\n{css}\n</style>")
                            _run()
                    else:
                        _run()

        decorated._decorated = True
        return decorated

    def render(self):
        raise ComponentDefinitionError(
            f"{type(self).__name__} must implement a render() method. "
            f"Call st.* functions imperatively and return None."
        )


class Anchor(Element):
    """Represents a Component's position in the element tree.

    An Anchor has the same key as its parent Component and renders its children
    in the right key_context, without creating its own fiber (the Component's
    Fiber already exists at this path).
    """

    def _render_decorator(self, render_func):
        def decorated():
            with set_context(key=self.key):
                render_func()
        decorated._decorated = True
        return decorated

    def render(self):
        for child in self.children:
            render(child)


class Value(Element):
    """Wraps a plain Python value as an Element, rendering it via st.write()."""

    def render(self):
        render(self.props.get("value"))
