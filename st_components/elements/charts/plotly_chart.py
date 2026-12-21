from typing import Any, Iterable

import streamlit as st

from ...core import Element, Ref
from ...core.access import callback, widget_key
from ..factory import widget_child
from ..prop_types import Height, PlotlySelectionMode, SelectionBehavior, Width


class plotly_chart(Element):
    def __init__(
        self,
        figure_or_data: Any = None,
        use_container_width: bool | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width = "stretch",
        height: Height = "content",
        theme: str | None = "streamlit",
        on_select: SelectionBehavior = "ignore",
        selection_mode: PlotlySelectionMode | Iterable[PlotlySelectionMode] = ("points", "box", "lasso"),
        config: dict[str, Any] | None = None,
        alt: str | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            figure_or_data=figure_or_data,
            ref=ref,
            use_container_width=use_container_width,
            width=width,
            height=height,
            theme=theme,
            on_select=on_select,
            selection_mode=selection_mode,
            config=config,
            alt=alt,
        )

    def render(self):
        figure_or_data = widget_child("figure_or_data")
        on_select = self.props.get("on_select", "ignore")
        st.plotly_chart(
            figure_or_data,
            key=widget_key(),
            on_select=callback(on_select) if callable(on_select) else on_select,
            **self._st_props("figure_or_data", "on_select"),
        )
