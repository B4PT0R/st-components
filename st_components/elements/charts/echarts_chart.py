from typing import Any, Literal

import streamlit as st

from ...core import Element, Ref
from ..factory import widget_callback, widget_child, widget_key
from ..prop_types import Height, SelectionBehavior, Width


class echarts_chart(Element):
    def __init__(
        self,
        spec: dict[str, Any] | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width = "stretch",
        height: Height = "content",
        theme: Literal["streamlit"] | None = "streamlit",
        on_select: SelectionBehavior = "ignore",
        renderer: Literal["canvas", "svg"] = "canvas",
        alt: str | None = None,
    ):
        super().__init__(
            key=key,
            ref=ref,
            spec=spec,
            width=width,
            height=height,
            theme=theme,
            on_select=on_select,
            renderer=renderer,
            alt=alt,
        )

    def render(self):
        st.echarts_chart(
            widget_child("spec"),
            key=widget_key(),
            on_select=widget_callback("on_select"),
            **self._st_props("spec", "on_select"),
        )
