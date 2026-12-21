"""Regression cases for interrupted renders and retained component instances."""
import gc
import weakref

import pytest

from st_components import App, Component, component
from st_components.core import fibers, use_effect, use_ref
from st_components.core.errors import HookOrderError
from st_components.core.store import resolve_component


def test_hook_count_cannot_grow_after_zero_hooks():
    class Panel(Component):
        def render(self):
            if self.props.extra:
                use_ref()

    App(Panel(key="panel", extra=False)).render()
    with pytest.raises(HookOrderError, match="Hook count changed"):
        App(Panel(key="panel", extra=True)).render()
    App(Panel(key="panel", extra=False)).render()


def test_interrupted_render_never_commits_an_effect():
    runs = []

    class Panel(Component):
        def render(self):
            use_effect(lambda: runs.append("ready"), deps=[])
            if self.props.fail:
                raise ValueError("aborted")

    with pytest.raises(ValueError, match="aborted"):
        App(Panel(key="panel", fail=True)).render()
    assert runs == []
    App(Panel(key="panel", fail=False)).render()
    assert runs == ["ready"]


def test_failed_effect_retries_without_replaying_successful_sibling():
    runs = []

    def flaky():
        runs.append("attempt")
        if runs.count("attempt") == 1:
            raise ValueError("retry")

    class Panel(Component):
        def render(self):
            use_effect(flaky, deps=[])
            use_effect(lambda: runs.append("other"), deps=[])

    with pytest.raises(ValueError, match="retry"):
        App(Panel(key="panel")).render()
    assert runs == ["attempt", "other"]
    App(Panel(key="panel")).render()
    assert runs == ["attempt", "other", "attempt"]


def test_update_failure_does_not_skip_effect_cleanup_or_replay_the_update():
    events = []

    class Panel(Component):
        def component_did_update(self, previous):
            events.append("update")
            raise RuntimeError("update failed")

        def render(self):
            value = self.state.get("value", 0)

            def effect():
                events.append(f"start {value}")
                return lambda: events.append(f"stop {value}")

            use_effect(effect, deps=[value])

    App(Panel(key="panel")).render()
    fibers()["app.panel"].state["value"] = 1
    with pytest.raises(RuntimeError, match="update failed"):
        App(Panel(key="panel")).render()
    assert events == ["start 0", "update", "stop 0", "start 1"]
    App(Panel(key="panel")).render()
    assert events == ["start 0", "update", "stop 0", "start 1"]


def test_manual_unmount_runs_cleanup_even_when_component_is_reused():
    events = []

    class Panel(Component):
        def render(self):
            use_effect(lambda: lambda: events.append("cleanup"), deps=[])

        def component_did_unmount(self):
            events.append("unmounted")

    panel = Panel(key="panel")
    App(panel).render()
    panel.unmount()
    assert events == ["cleanup", "unmounted"]
    assert resolve_component(panel._component_id) is None
    assert "app.panel" not in fibers()


def test_reset_restores_props_and_children_on_same_instance():
    seen = []

    class Panel(Component):
        def render(self):
            seen.append((self.props.color, self.props.get("added"), tuple(self.children)))

    panel = Panel("original", key="panel", color="blue")
    App(panel).render()
    panel.ref(color="red", added=True)("override")
    App(panel).render()
    panel.ref.reset()
    App(panel).render()
    assert seen == [("blue", None, ("original",)), ("red", True, ("override",)), seen[0]]


def test_function_component_cache_does_not_retain_old_scripts():
    def view(props):
        pass

    wrapped = component(view)
    assert component(view).component_class is wrapped.component_class
    ref = weakref.ref(view)
    del view, wrapped
    gc.collect()
    assert ref() is None


def test_cleanup_failure_detaches_once_and_runs_unmount_callback():
    events = []

    def cleanup():
        events.append("cleanup")
        raise ValueError("cleanup failed")

    class Panel(Component):
        def render(self):
            use_effect(lambda: cleanup, deps=[])

        def component_did_unmount(self):
            events.append("unmounted")

    panel = Panel(key="panel")
    App(panel).render()
    with pytest.raises(ValueError, match="cleanup failed"):
        App("other").render()
    assert events == ["cleanup", "unmounted"]
    assert resolve_component(panel._component_id) is None
    assert "app.panel" not in fibers()


def test_scoped_fragment_reads_overrides_on_each_partial_rerun(monkeypatch):
    from st_components.elements import fragment
    from tests._mock import _mock_st

    callbacks = []
    seen = []

    def fake_fragment(**kwargs):
        def decorate(fn):
            callbacks.append(fn)
            return fn
        return decorate

    class Label(Component):
        def render(self):
            seen.append(self.props.text)

    monkeypatch.setattr(_mock_st.fragment, "side_effect", fake_fragment)
    panel = fragment(key="panel", scoped=True)(Label(key="label", text="before"))
    App(panel).render()
    panel.ref(Label(key="label", text="after"))
    callbacks[0]()
    panel.ref.reset()
    callbacks[0]()
    assert seen == ["before", "after", "before"]


def test_previous_ignores_failed_render():
    from st_components.core import use_previous

    seen = []

    class Label(Component):
        def render(self):
            before = use_previous(self.props.value)
            if self.props.value == "broken":
                raise ValueError("broken")
            seen.append(before)

    App(Label(key="label", value="first")).render()
    with pytest.raises(ValueError, match="broken"):
        App(Label(key="label", value="broken")).render()
    App(Label(key="label", value="last")).render()
    assert seen == [None, "first"]
