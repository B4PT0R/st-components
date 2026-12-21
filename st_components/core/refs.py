"""Ref system — path-based handles for navigating and mutating the component tree.

A Ref points to a node (Component or Element) by its fiber path.  It supports:
- Reading state: ``ref.state``
- Navigating: ``ref.parent``, ``ref["child"]``, ``ref.child``
- Overriding props/children from callbacks: ``ref(color="blue")("new child")``
- Resetting: ``ref.reset()``, ``ref.reset_widget()``
"""
from .access import get_state, reset_element
from .errors import RefError, StcTypeError, StcValueError, UnresolvedRefError
from .models import ElementFiber
from .store import fibers


def validate_key(key):
    if not isinstance(key, str) or not key or "." in key:
        raise StcValueError(
            f"Invalid key {key!r}: use a non-empty string without dots. "
            "For nested paths use get_ref('panel.field') or ref['panel']['field']."
        )


class Ref:
    """Handle for accessing any node in the component tree.

    Supports reading state, overriding props/children from callbacks,
    navigating to the parent, and resetting overrides.

    ::

        # From a component:
        me = self.ref                         # ref to self
        child = self.get_ref("panel.results")  # ref to a child

        # Navigate up:
        child.parent                       # ref to "panel"
        child.parent.parent                # ref to the component

        # Override from a callback:
        child("new_child_a", "new_child_b")
        child(color="blue")("styled child")
        child.reset()
    """

    __slots__ = ("path", "_kind")

    def __init__(self):
        self.path = None
        self._kind = None

    @property
    def kind(self):
        """Follow the current occupant even if this path was rebound."""
        fiber = fibers().get(self.path) if self.path is not None else None
        if fiber is None:
            return self._kind
        return "element" if isinstance(fiber, ElementFiber) else "component"

    def __getitem__(self, key):
        """Navigate to a child node by key.

        ::

            ref = self.ref
            ref["panel"]["results"]        # Ref("app.page.panel.results")
            ref["panel"]["results"]("new") # override children
        """
        path = self._require_path()
        validate_key(key)
        return Ref._from_path(f"{path}.{key}")

    def __getattr__(self, name):
        """Shorthand for ``ref[name]`` — attribute-style navigation.

        Use bracket access for keys that collide with Ref methods::

            ref.panel.results          # same as ref["panel"]["results"]
        """
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self[name]
        except RuntimeError:
            raise AttributeError(name)

    @classmethod
    def _from_path(cls, path):
        """Create a resolved Ref from an absolute fiber path."""
        ref = cls()
        ref.path = path
        ref._kind = "component"
        return ref

    def __repr__(self):
        if self.path is None:
            return "Ref(unresolved)"
        return f"Ref({self.path!r})"

    def _resolve(self, path, kind):
        self.path = path
        self._kind = kind

    def _require_path(self):
        if self.path is None:
            raise UnresolvedRefError(
                "Ref is unresolved — attach it to a Component or Element via the ref= prop "
                "and render the tree first."
            )
        return self.path

    # ── Read ─────────────────────────────────────────────────────────────

    @property
    def state(self):
        """Return the current state of the referenced node."""
        return get_state(self._require_path())

    @property
    def handle(self):
        """Return the Streamlit container handle, or ``None``."""
        s = self.state
        return getattr(s, "handle", None) if s else None

    # ── Navigate ─────────────────────────────────────────────────────────

    @property
    def parent(self):
        """Return a Ref to the parent node, or ``None`` for the root."""
        path = self._require_path()
        parts = path.split(".")
        if len(parts) <= 1:
            return None
        return Ref._from_path(".".join(parts[:-1]))

    # ── Override ─────────────────────────────────────────────────────────

    def __call__(self, *children, **props):
        """Override props and/or children on the target's fiber.

        Returns ``self`` for chaining::

            ref(color="blue")(child_a, child_b)
        """
        path = self._require_path()
        fiber = fibers().get(path)
        if fiber is None:
            return self

        if "key" in props or "ref" in props:
            raise RefError(f"Cannot override key or ref on {path!r}; set them on the parent instead.")
        overrides = dict(fiber.overrides) if fiber.overrides else {}
        if props:
            overrides["props"] = {**(overrides.get("props") or {}), **props}
        if children:
            overrides["children"] = list(children)
        fiber.overrides = overrides or None
        return self

    def reset(self):
        """Clear all overrides — the target reverts to parent-passed values."""
        path = self._require_path()
        fiber = fibers().get(path)
        if fiber is not None:
            fiber.overrides = None

    def reset_widget(self):
        """Reset an Element's widget value in session_state."""
        path = self._require_path()
        if self.kind != "element":
            raise RefError(
                f"reset_widget() is only available for Element refs, "
                f"but this Ref points to a {self.kind!r} (path={self.path!r})."
            )
        reset_element(path)


def bind_ref(target, path, kind):
    """Resolve a Ref passed via the ``ref=`` prop, binding it to the target's fiber path."""
    ref = target.props.get("ref")
    if ref is not None:
        if not isinstance(ref, Ref):
            raise StcTypeError(f"ref= prop must be a Ref instance, got {type(ref).__name__!r}.")
        ref._resolve(path, kind)
