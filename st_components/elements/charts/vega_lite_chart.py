from typing import Any, Iterable

import streamlit as st

from ...core import Element, Ref
from ...core.access import callback, widget_key
from ..factory import widget_child
from ..prop_types import Height, SelectionBehavior, Width


class vega_lite_chart(Element):
    def __init__(
        self,
        data: Any = None,
        spec: Any | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width | None = None,
        height: Height = "content",
        use_container_width: bool | None = None,
        theme: str | None = "streamlit",
        on_select: SelectionBehavior = "ignore",
        selection_mode: str | Iterable[str] | None = None,
        alt: str | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            data=data,
            spec=spec,
            ref=ref,
            width=width,
            height=height,
            use_container_width=use_container_width,
            theme=theme,
            on_select=on_select,
            selection_mode=selection_mode,
            alt=alt,
        )

    def render(self):
        data = widget_child("data")
        on_select = self.props.get("on_select", "ignore")
        st.vega_lite_chart(
            data,
            key=widget_key(),
            on_select=callback(on_select) if callable(on_select) else on_select,
            **self._st_props("data", "on_select"),
        )
