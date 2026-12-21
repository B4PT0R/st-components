from typing import Any

import streamlit as st

from ...core import Element, Ref
from ..factory import widget_child
from ..prop_types import Height, Width


class graphviz_chart(Element):
    def __init__(
        self,
        figure_or_dot: Any = None,
        use_container_width: bool | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width = "content",
        height: Height = "content",
        alt: str | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            figure_or_dot=figure_or_dot,
            ref=ref,
            use_container_width=use_container_width,
            width=width,
            height=height,
            alt=alt,
        )

    def render(self):
        st.graphviz_chart(widget_child("figure_or_dot"), **self._st_props("figure_or_dot"))
