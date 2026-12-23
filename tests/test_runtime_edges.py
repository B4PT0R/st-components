"""Regression tests at the boundary between Streamlit and the component tree."""

from unittest.mock import Mock

import pytest
from modict import MISSING
from st_components import App, Component, QueryParams
from st_components.core.access import widget_key
from st_components.core.errors import RefError
from st_components.core.query_params import query_params
from st_components.core.rerun import check_rerun, rerun, wait
from st_components.elements import data_editor, radio, selectbox, sidebar, text_input

from tests._mock import _mock_st, _session_data


def test_sidebar_visibility_is_initialized_once_per_mount(monkeypatch):
    css = Mock()
    monkeypatch.setattr(_mock_st, "html", css)
    rendered = []

    class Content(Component):
        def render(self):
            rendered.append(True)

    def mount(visible):
        panel = sidebar(key="panel", visible=visible)(Content(key="child"))
        App(panel).render()
        return panel.ref.handle

    handle = mount(False)
    assert not handle.visible
    assert not mount(True).visible
    assert not rendered
    assert "stExpandSidebarButton" in css.call_args.args[0]
    css.reset_mock()
    handle.show()
    assert mount(False).visible
    assert rendered == [True]
    css.assert_not_called()
    assert handle.write is _mock_st.sidebar.write
    with handle:
        pass
    handle.hide()
    assert not mount(True).visible
    assert rendered == [True]
    App(Content(key="other")).render()
    assert mount(True).visible


def test_navigated_ref_follows_live_node_kind():
    class Panel(Component):
        def render(self):
            return self.props.child

    panel = Panel(key="panel", child=text_input(key="name", label="Name"))
    App(panel).render()
    ref = panel.ref.name
    assert ref.kind == "element"
    ref.reset_widget()
    assert widget_key(ref.path).endswith("#1")
    App(Panel(key="panel", child=Panel(key="name", child=None))).render()
    assert ref.kind == "component"
    with pytest.raises(RefError):
        ref.reset_widget()


def test_editor_callback_after_render_uses_its_own_input(monkeypatch):
    edit = Mock()
    monkeypatch.setattr(_mock_st, "data_editor", edit)
    seen = []
    data = [{"count": 1}]
    edited = [{"count": 2}]
    edit.return_value = data
    resolve = Mock(return_value=edited)
    monkeypatch.setattr(data_editor, "_resolve_output", staticmethod(resolve))
    App(data_editor(key="ed", on_change=seen.append)(data)).render()
    resolve.assert_not_called()
    _session_data["app.ed.raw"] = {"edited_rows": {0: {"count": 2}}}
    edit.call_args.kwargs["on_change"]()
    resolve.assert_called_once_with(data, _session_data["app.ed.raw"])
    assert seen == [edited]


@pytest.mark.parametrize("widget", [radio, selectbox])
def test_indexed_default_uses_position_without_truth_testing(widget):
    class Options:
        def __bool__(self):
            raise ValueError("ambiguous truth value")

        def __len__(self):
            return 2

        def __getitem__(self, index):
            return ("one", "two")[index]

    assert widget(options=Options(), key="x", index=1).get_output(MISSING) == "two"


def test_rejected_url_write_leaves_proxy_consistent(monkeypatch):
    class Params(QueryParams):
        limit: int = 5

    url = Mock()
    url.to_dict.return_value = {"limit": "10"}
    url.update.side_effect = RuntimeError("read-only")
    monkeypatch.setattr(_mock_st, "query_params", url)
    params = query_params(Params)
    assert params.limit == 10
    with pytest.raises(RuntimeError, match="read-only"):
        params.update(limit=42)
    assert params.limit == 10


def test_query_params_validate_the_whole_batch_before_writing(monkeypatch):
    class Params(QueryParams):
        limit: int = 5
        page: str = "home"

    url = Mock()
    url.to_dict.return_value = {}
    monkeypatch.setattr(_mock_st, "query_params", url)
    params = query_params(Params)
    with pytest.raises(TypeError):
        params.update(page="new", limit="wrong")
    assert params.page == "home"
    url.update.assert_not_called()


def test_rerun_propagates_unexpected_errors(monkeypatch):
    native = Mock(side_effect=RuntimeError("broken"))
    monkeypatch.setattr(_mock_st, "rerun", native)
    with pytest.raises(RuntimeError, match="broken"):
        rerun(wait=False)
    native.assert_called_once_with()


def test_wait_keeps_latest_deadline(monkeypatch):
    from importlib import import_module

    runtime = import_module("st_components.core.rerun")
    clock = Mock()
    clock.monotonic.side_effect = [10, 11, 12]
    monkeypatch.setattr(runtime, "time", clock)
    native = Mock()
    monkeypatch.setattr(_mock_st, "rerun", native)
    wait(5)
    rerun(wait=2)
    check_rerun()
    clock.sleep.assert_called_once_with(3)
    native.assert_called_once_with()


def test_provider_root_can_render_multiple_children():
    from st_components.core import create_context, use_context

    theme = create_context({"mode": "default"})
    modes = []

    class Label(Component):
        def render(self):
            modes.append(use_context(theme).mode)

    App(theme.Provider(key="theme", data={"mode": "dark"})(Label(key="a"), Label(key="b"))).render()
    assert modes == ["dark", "dark"]


def test_empty_child_does_not_shift_auto_keys_or_hide_false_values():
    from st_components.core import fibers

    class Empty(Component):
        def render(self):
            return None

    class Panel(Component):
        def render(self):
            return None, Empty(), False, 0

    App(Panel(key="panel")).render()
    assert set(fibers()) == {
        "app",
        "app.panel",
        "app.panel.Empty_1",
        "app.panel.value_2",
        "app.panel.value_3",
    }
