from typing import Literal

import streamlit as st

from ...core import KEY, Element, Ref, render
from ..factory import render_handle
from ..prop_types import Gap, Height, WidthWithoutContent


class SidebarHandle:
    """Keep visibility across renders and delegate container operations to Streamlit."""

    def __init__(self, visible: bool):
        self._visible = visible

    @property
    def visible(self) -> bool:
        return self._visible

    def show(self) -> None:
        self._visible = True

    def hide(self) -> None:
        self._visible = False

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return getattr(st.sidebar, name)

    def __enter__(self):
        return st.sidebar.__enter__()

    def __exit__(self, *args):
        return st.sidebar.__exit__(*args)


class sidebar(Element):
    """Initialize visibility once per mount. Use the handle for subsequent changes."""

    def __init__(
        self, *, key: str | None = None, ref: Ref | None = None, visible: bool = True
    ):
        Element.__init__(self, key=key, ref=ref, visible=visible)

    def render(self):
        if self.state.handle is None:
            self.state.handle = SidebarHandle(self.props.visible)
        if not self.state.handle.visible:
            # Streamlit can retain an empty sidebar after its last child disappears.
            st.html("""
                <style>
                [data-testid="stSidebar"], [data-testid="stExpandSidebarButton"] {
                    display: none;
                }
                </style>
            """)
            return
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
