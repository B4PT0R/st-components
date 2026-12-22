"""Check rendered calls against Streamlit outside the suite's mocked runtime."""

import json
import subprocess
import sys

import pytest

from st_components import elements
from st_components.core import ctx, render
from tests._mock import _mock_st, fake_ctx


def test_chart_and_image_call_signatures():
    ctx.replace("key", [fake_ctx("app")])
    wrappers = [
        elements.image(key="img", image="example.png", alt="Example"),
        elements.pyplot(key="plot", alt="Example")(object()),
        elements.plotly_chart(key="plotly", figure_or_data={}, alt="Example"),
        elements.vega_lite_chart(key="vega", spec={}, alt="Example"),
    ]
    calls = {}
    for wrapper in wrappers:
        render(wrapper)
        name = type(wrapper).__name__
        args, kwargs = getattr(_mock_st, name).call_args
        assert kwargs["alt"] == "Example"
        calls[name] = (len(args), list(kwargs))

    # Only the argument shapes cross the process boundary, never chart objects.
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import inspect
import json
import sys
import streamlit as st

for name, (count, keywords) in json.load(sys.stdin).items():
    inspect.signature(getattr(st, name)).bind(*([None] * count), **dict.fromkeys(keywords))
""",
        ],
        input=json.dumps(calls),
        text=True,
        check=True,
    )


def test_pyplot_requires_figure():
    ctx.replace("key", [fake_ctx("app")])
    with pytest.raises(ValueError, match="Matplotlib figure"):
        render(elements.pyplot(key="empty"))


def test_native_signatures_and_gallery():
    subprocess.run([sys.executable, "-m", "tests.native_streamlit"], check=True, timeout=60)


@pytest.mark.parametrize("mode", ["ignore", "rerun"])
def test_widget_callback_modes(mode):
    ctx.replace("key", [fake_ctx("app")])
    render(elements.pagination(5, key="pages", on_change=mode, persist_state="session"))
    kwargs = _mock_st.pagination.call_args.kwargs
    assert kwargs["key"] == "app.pages.raw"
    assert kwargs["on_change"] == mode
    assert kwargs["persist_state"] == "session"


@pytest.mark.parametrize("name", [
    "button", "download_button", "link_button", "form_submit_button",
    "menu_button", "pills", "segmented_control", "popover",
])
def test_button_size_is_opt_in(name):
    widget = getattr(elements, name)
    assert "size" not in widget(key="default").props
    assert widget(key="small", size="small").props.size == "small"


def test_date_filters_preserve_false_and_empty_values():
    ctx.replace("key", [fake_ctx("app")])
    render(elements.date_input(key="date", quick_select_options=False, disabled_dates=[]))
    options = _mock_st.date_input.call_args.kwargs
    assert options["quick_select_options"] is False
    assert options["disabled_dates"] == []
    assert "enabled_dates" not in options
