"""Run in a fresh interpreter because tests/conftest.py replaces Streamlit."""

import inspect
import json
import sys
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from st_components import elements


def check_signatures():
    # Children, callback arguments and fragment execution belong to the framework.
    exceptions = {
        "fragment": {"func"},
        "image": {"use_column_width"},
        "spinner": {"_cache"},
    }
    for name in elements.__all__:
        if name in {"column", "tab", "sidebar", "bottom"}:
            continue
        native = inspect.signature(getattr(st, name)).parameters
        wrapper = inspect.signature(getattr(elements, name)).parameters
        missing = native.keys() - wrapper.keys() - {"args", "kwargs", "key"}
        assert not missing - exceptions.get(name, set()), (name, missing)


def check_readme_counter():
    readme = Path(__file__).resolve().parents[1] / "README.md"
    example = readme.read_text(encoding="utf-8").split("```python", 1)[1].split("```", 1)[0]
    app = AppTest.from_string(example, default_timeout=15).run()
    assert not app.exception
    app.button[0].click().run()
    app.button[0].click().run()
    assert not app.exception
    assert [b.label for b in app.button] == ["Tea (2)", "Coffee (0)"]


def check_example_source():
    path = Path(__file__).resolve().parents[1] / "examples" / "01_hello.py"
    app = AppTest.from_file(str(path), default_timeout=15).run()
    assert not app.exception
    assert "class Counter(" in app.code[0].value
    assert "class HelloDemo(" not in app.code[0].value
    assert 'Counter(key="counter_2")' in app.code[1].value
    source = app.expander[0]
    assert source.label == "View full example source"
    assert source.code[0].value.strip() == path.read_text(encoding="utf-8").strip()


def check_gallery():
    path = Path(__file__).resolve().parents[1] / "examples" / "06_elements.py"
    app = AppTest.from_file(str(path), default_timeout=15).run()
    assert not app.exception
    for name in (
        "column",
        "columns",
        "tab",
        "grid",
        "bottom",
        "skeleton",
        "pagination",
        "pdf",
        "plotly_chart",
        "pyplot",
        "data_editor",
        "mermaid_chart",
        "echarts_chart",
        "text_input",
        "tabs",
        "expander",
        "fragment",
    ):
        app.selectbox[0].select(name).run()
        assert not app.exception, (name, [error.message for error in app.exception])
        assert not app.error, (name, [error.value for error in app.error])
        assert app.subheader[0].value == name
        if name == "column":
            assert [col.caption[0].value for col in app.columns] == ["Left column", "Right column"]
        if name == "tab":
            assert [tab.label for tab in app.tabs] == ["Overview", "Details"]
        if name == "pagination":
            assert app.pagination[0].value == 2
            app.pagination[0].select(4).run()
            assert not app.exception and not app.error
            assert app.pagination[0].value == 4


def check_multipage_navigation():
    root = Path(__file__).resolve().parents[1] / "examples" / "16_multipage"
    # Mirror the entrypoint directory added by streamlit run.
    with patch.object(sys, "path", [str(root), *sys.path]):
        app = AppTest.from_file(str(root / "app.py"), default_timeout=15).run()
        assert not app.exception
        team = next(field for field in app.sidebar.text_input if field.label == "Shared team")
        team.set_value("Operations").run()
        app.switch_page("views/report_page.py").run()
        assert not app.exception and not app.error
        assert app.title[0].value == "Report page"
        assert any(field.value == "Operations" for field in app.sidebar.text_input)
        metrics = {m.label: m.value for m in app.metric}
        assert metrics["Shared team"] == "Operations"
        assert metrics["Context mode"] == "multipage-demo"


def check_session_isolation():
    # A callback runs before begin_render_cycle. Rendering B between the first
    # run and the click in A must not redirect that callback to B's fibers.
    script = """
import streamlit as st
from st_components.core.context import ctx
from st_components.core.store import begin_render_cycle, fibers

def verify():
    st.session_state.correct_tree = fibers() is st.session_state.expected_tree
    st.session_state.clean_stack = ctx.current("marker") is None

begin_render_cycle()
st.session_state.expected_tree = fibers()
ctx.push("marker", "rendering")
st.button("Verify", on_click=verify)
"""
    first = AppTest.from_string(script).run()
    second = AppTest.from_string(script).run()
    assert not first.exception and not second.exception
    first.button[0].click().run()
    assert not first.exception
    assert first.session_state.correct_tree
    assert first.session_state.clean_stack


def parallel_app():
    from threading import Barrier, get_ident
    import streamlit as st
    from st_components import App, Component
    from st_components.core.store import fibers
    from st_components.elements import fragment, text_input
    from st_components.core.hooks import use_effect

    barrier = Barrier(2, timeout=4)
    log = st.session_state.setdefault("log", [])

    class Branch(Component):
        def component_did_unmount(self):
            log.append(("unmount", self._fiber_key))

        def render(self):
            path = self._fiber_key
            use_effect(lambda: log.append(("effect", path)), deps=[])
            if not st.session_state.get("single"):
                barrier.wait()
            log.append(("render", path, get_ident()))
            return text_input(key="field", label=path, value=path)

    class Root(Component):
        def render(self):
            sides = ("left",) if st.session_state.get("single") else ("left", "right")
            return tuple(fragment(key=side, parallel=True)(Branch(key="branch")) for side in sides)

    App(Root(key="root")).render()
    st.session_state.snapshot = list(fibers())
    st.session_state.after = list(log)


def check_parallel_fragments():
    app = AppTest.from_function(parallel_app, default_timeout=15).run()
    assert not app.exception, [e.message for e in app.exception]
    paths = {"app.root.left.branch", "app.root.right.branch"}
    assert {widget.key for widget in app.text_input} == {path + ".field.raw" for path in paths}
    events = app.session_state.after
    assert [event[0] for event in events] == ["render", "render", "effect", "effect"]
    assert events[0][2] != events[1][2]
    assert {event[1] for event in events[2:]} == paths

    app.session_state["single"] = True
    app.run()
    assert not app.exception, [e.message for e in app.exception]
    assert app.session_state.after[-1] == ("unmount", "app.root.right.branch")
    assert len(app.session_state.after) == 6
    assert "app.root.left.branch.field" in app.session_state.snapshot
    assert not any(key.startswith("app.root.right") for key in app.session_state.snapshot)


def check_fragment_interaction():
    path = Path(__file__).resolve().parents[1] / "examples" / "10_fragments.py"
    app = AppTest.from_file(str(path), default_timeout=15).run()
    assert not app.exception
    right = next(button for button in app.button if ".right.counter." in button.key)
    right.click().run()
    assert not app.exception and not app.error
    assert [(m.label, m.value) for m in app.metric[-4:]] == [
        ("Left", "0"),
        ("Renders", "1"),
        ("Right", "1"),
        ("Renders", "2"),
    ]


def identity_app():
    import streamlit as st
    from st_components import App, Component, State
    from st_components.elements import text_input

    class Reader(Component):
        class Defaults(State):
            count: int = 0

        def render(self):
            self.state.count += 1
            st.session_state.count = self.state.count
            return text_input(key="name", label="Name", value="reader")

    class Editor(Component):
        class Defaults(State):
            count: int = 100

        def render(self):
            st.session_state.count = self.state.count
            return text_input(key="name", label="Name", value="editor")

    view = Editor if st.session_state.get("edit") else Reader
    App(view(key="slot")).render()


def check_fiber_identity():
    app = AppTest.from_function(identity_app, default_timeout=15).run()
    assert not app.exception and app.session_state.count == 1
    app.text_input[0].set_value("custom").run()
    assert not app.exception and app.session_state.count == 2
    assert app.text_input[0].value == "custom"
    app.session_state["edit"] = True
    app.run()
    assert not app.exception and app.session_state.count == 100
    assert app.text_input[0].value == "editor"
    app.session_state["edit"] = False
    app.run()
    assert not app.exception and app.session_state.count == 1
    assert app.text_input[0].value == "reader"


def check_editor_edits():
    rows = [{"count": 1}, {"count": 7}]
    editor = elements.data_editor(key="editor", data=rows, num_rows="dynamic")
    edits = {"edited_rows": {0: {"count": 3}}, "deleted_rows": [1], "added_rows": [{"count": 5}]}
    assert editor.get_output(edits) == [{"count": 3}, {"count": 5}]
    assert rows == [{"count": 1}, {"count": 7}]


def query_app():
    from st_components import App, QueryParams

    class Params(QueryParams):
        limit: int = 5

    app = App(query_params=Params)
    app.params.update(limit="10", tags=["alpha", "beta"])
    assert app.params.limit == 10


def check_url_update():
    app = AppTest.from_function(query_app, default_timeout=15).run()
    assert not app.exception
    assert app.query_params["limit"] == "10"
    assert app.query_params["tags"] == ["alpha", "beta"]


def check_forms_dialogs():
    path = Path(__file__).resolve().parents[1] / "examples/18_forms_dialogs.py"
    app = AppTest.from_file(str(path)).run()
    app.button[0].click().run()
    assert app.caption[0].value == "Title is required."
    app.text_input[0].set_value("Draft")
    app.text_area[0].set_value("Notes")
    app.button[0].click().run()
    assert app.text_input[1].value == "Draft"
    app.text_input[1].set_value("Discard me")
    app.button[2].click().run()  # cancel
    assert len(app.text_input) == 1 and json.loads(app.json[0].value) == {}
    app.button[0].click().run()
    assert app.text_input[1].value == "Draft"
    app.text_input[1].set_value("   ")
    app.button[1].click().run()
    assert any(c.value == "Title is required." for c in app.caption)
    app.text_input[1].set_value("Edited")
    app.text_area[1].set_value("New notes")
    app.button[1].click().run()  # save
    assert not app.exception and len(app.text_input) == 1
    saved = {"title": "Edited", "notes": "New notes"}
    assert json.loads(app.json[0].value) == saved
    assert (app.text_input[0].value, app.text_area[0].value) == ("Edited", "New notes")
    app.button[0].click().run()
    assert (app.text_input[1].value, app.text_area[1].value) == ("Edited", "New notes")
    app.text_area[1].set_value("Discard this too")
    app.button[2].click().run()
    assert app.text_area[0].value == "New notes" and json.loads(app.json[0].value) == saved
    assert any("reset_widget()" in block.value for block in app.code[:-1])


def check_literal_widget_keys():
    app = AppTest.from_string("""
from st_components import App
from st_components.elements import container, text_input
App(container(key="été")(
    text_input(key="a.b")("Literal"),
    container(key="a")(text_input(key="b")("Nested")),
)).render()
""").run()
    app.text_input[0].set_value("one").run()
    app.text_input[1].set_value("two").run()
    assert not app.exception
    assert [field.value for field in app.text_input] == ["one", "two"]


def check_review_queue():
    path = Path(__file__).resolve().parents[1] / "examples/19_review_queue.py"
    app = AppTest.from_file(str(path)).run()
    app.text_input[0].set_value("Reviewed").run()
    app.button[1].click().run()
    for _ in range(3):
        app.button[0].click().run()
        assert not app.exception
        assert [field.value for field in app.text_input] == ["", "Reviewed"]
        assert [button.label for button in app.button[1:3]] == ["Approve", "Reopen"]
        app.button[0].click().run()
        assert [field.value for field in app.text_input] == ["Reviewed", ""]


def check_sidebar_visibility():
    app = AppTest.from_string("""
from st_components import App, Component
from st_components.elements import sidebar, button, markdown

class Menu(Component):
    def render(self):
        return (
            button(key="show", on_click=lambda: self.panel.handle.show())("Show"),
            button(key="hide", on_click=lambda: self.panel.handle.hide())("Hide"),
            sidebar(key="panel", visible=False)(markdown(key="body")("Menu")),
        )

App(Menu(key="menu")).render()
""").run()
    assert not app.sidebar.markdown
    app.button[0].click().run()
    assert app.sidebar.markdown[0].value == "Menu"
    app.run()
    assert app.sidebar.markdown[0].value == "Menu"
    app.button[1].click().run()
    assert not app.exception
    assert not app.sidebar.markdown


if __name__ == "__main__":
    check_sidebar_visibility()
    check_literal_widget_keys()
    check_review_queue()
    check_forms_dialogs()
    check_url_update()
    check_editor_edits()
    check_fiber_identity()
    check_fragment_interaction()
    check_parallel_fragments()
    check_session_isolation()
    check_signatures()
    check_readme_counter()
    check_example_source()
    check_multipage_navigation()
    check_gallery()
