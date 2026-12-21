from typing import Literal

import streamlit as st

from ...core import KEY, Element, Ref, render
from ..factory import render_handle
from ..prop_types import Gap, Height, WidthWithoutContent


class sidebar(Element):
    def __init__(self, *, key: str | None = None, ref: Ref | None = None):
        Element.__init__(self, key=key, ref=ref)

    def render(self):
        self.state.handle = st.sidebar
        with render_handle(st.sidebar, self._fiber_key):
            for child in self.children:
                render(child)


class empty(Element):
    def __init__(self, *, key: str | None = None, ref: Ref | None = None):
        Element.__init__(self, key=key, ref=ref)

    def render(self):
        placeholder = st.empty()
        self.state.handle = placeholder
        if self.children:
            with render_handle(placeholder, self._fiber_key):
                render(self.children[0])


class bottom(Element):
    def __init__(self, *, key: str | None = None, ref: Ref | None = None):
        super().__init__(key=key, ref=ref)

    def render(self):
        self.state.handle = st.bottom
        with render_handle(st.bottom, self._fiber_key):
            for child in self.children:
                render(child)


class grid(Element):
    def __init__(
        self,
        columns: Literal["auto"] | int = "auto",
        *,
        key: str | None = None,
        ref: Ref | None = None,
        min_column_width: Literal["auto"] | int = "auto",
        wrap: bool = True,
        gap: Gap | tuple[Gap, Gap] | list[Gap] = "small",
        vertical_alignment: Literal["top", "center", "bottom"] = "top",
        border: bool = False,
        row_height: Literal["content"] | int = "content",
        width: WidthWithoutContent = "stretch",
        height: Height = "content",
        dense: bool = False,
    ):
        super().__init__(
            key=key,
            ref=ref,
            columns=columns,
            min_column_width=min_column_width,
            wrap=wrap,
            gap=gap,
            vertical_alignment=vertical_alignment,
            border=border,
            row_height=row_height,
            width=width,
            height=height,
            dense=dense,
        )

    def render(self):
        handle = st.grid(key=KEY("raw"), **self._st_props())
        self.state.handle = handle
        with render_handle(handle, self._fiber_key):
            for child in self.children:
                render(child)
