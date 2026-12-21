from typing import Any

import streamlit as st

from ...core import Element, Ref
from ..factory import widget_child
from ..prop_types import Width


class pyplot(Element):
    def __init__(
        self,
        fig: Any = None,
        clear_figure: bool = False,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width = "stretch",
        use_container_width: bool | None = None,
        alt: str | None = None,
        **kwargs: Any,
    ):
        Element.__init__(
            self,
            key=key,
            fig=fig,
            ref=ref,
            clear_figure=clear_figure,
            width=width,
            use_container_width=use_container_width,
            alt=alt,
            **kwargs,
        )

    def render(self):
        fig = widget_child("fig")
        if fig is None:
            raise ValueError("pyplot requires a Matplotlib figure via fig= or as a child")
        st.pyplot(fig, **self._st_props("fig"))
