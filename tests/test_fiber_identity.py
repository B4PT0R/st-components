"""A tree position may be reused only by the same logical node type."""

from st_components import App, Component, State, component
from st_components.core import Element, fibers, use_effect, use_ref
from st_components.core.store import resolve_component
from st_components.elements import fragment, text_input
from tests._mock import _session_data


def test_switch_remounts_entire_branch_before_replacement():
    events = []

    class Child(Component):
        def render(self):
            use_effect(lambda: lambda: events.append("cleanup"), deps=[])
            return text_input(key="field", label="Name", value="new")

        def component_did_unmount(self):
            events.append("child unmount")

    class Read(Component):
        class ReadState(State):
            mode: str = "read"

        def render(self):
            use_ref()
            return Child(key="child")

        def component_did_unmount(self):
            events.append(self.state.mode)

    class Edit(Component):
        class EditState(State):
            mode: str = "edit"

        def component_did_mount(self):
            events.append(self.state.mode)

        def render(self):
            return Child(key="child")

    old = Read(key="panel")
    sibling = Child(key="panel2")
    App(old, sibling).render()
    previous = fibers()["app.panel.child"]
    previous.keep_alive = True
    other = sibling.fiber
    old.ref(hidden=True)
    old.child(extra=1)
    _session_data["app.panel.child.field.raw"] = "stale"
    new = Edit(key="panel")
    App(new, sibling).render()

    assert events == ["cleanup", "child unmount", "read", "edit"]
    assert isinstance(new.state, Edit.EditState)
    assert not old.is_mounted and old.fiber is None
    assert resolve_component(old._component_id) is None
    assert "hidden" not in new.props
    assert new.fiber.overrides is None and not new.fiber.hooks
    assert fibers()["app.panel.child"] is not previous
    assert fibers()["app.panel.child"].overrides is None
    assert fibers()["app.panel.child.field"].widget_key != "app.panel.child.field.raw"
    assert "app.panel.child.field.raw" not in _session_data
    assert sibling.fiber is other


def test_element_component_and_fragment_share_a_slot_safely():
    events = []

    class First(Element):
        def render(self):
            use_effect(lambda: lambda: events.append("first"), deps=[])

    class Second(Element):
        def render(self):
            use_effect(lambda: lambda: events.append("second"), deps=[])

    @component
    def Third(props):
        use_effect(lambda: lambda: events.append("third"), deps=[])

    for node in (First, Second, Third, fragment, First):
        App(node(key="slot")).render()
    assert events == ["first", "second", "third"]


def test_redeclared_function_keeps_state_but_another_function_remounts():
    def make_view():
        @component
        def View(props):
            use_ref("ok")
        return View

    @component
    def Editor(props):
        pass

    App(make_view()(key="slot")).render()
    first = fibers()["app.slot"]
    first.state.count = 42
    App(make_view()(key="slot")).render()
    assert fibers()["app.slot"] is first
    assert first.state.count == 42
    App(Editor(key="slot")).render()
    assert "count" not in fibers()["app.slot"].state


def test_reusing_previous_instance_after_switch_restarts_from_constructor_state():
    class First(Component):
        def __init__(self):
            super().__init__(key="slot")
            self.state = {"count": 3}

        def render(self):
            pass

    class Second(Component):
        def render(self):
            pass

    first = First()
    App(first).render()
    first.state.count = 8
    App(Second(key="slot")).render()
    App(first).render()
    assert first.state.count == 3
