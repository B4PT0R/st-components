import streamlit as st

from ...core import Element, Ref
from ..factory import widget_child
from ..prop_types import Width


class mermaid_chart(Element):
    def __init__(
        self,
        body: str = "",
        *,
        key: str,
        ref: Ref | None = None,
        width: Width = "stretch",
        alt: str | None = None,
    ):
        super().__init__(key=key, ref=ref, body=body, width=width, alt=alt)

    def render(self):
        st.mermaid_chart(widget_child("body"), **self._st_props("body"))
