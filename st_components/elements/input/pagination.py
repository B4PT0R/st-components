import streamlit as st

from ...core import Element, Ref
from ..factory import widget_callback, widget_key
from ..prop_types import BindOption, ChangeHandler, PersistState, Width


class pagination(Element):
    _default_output_prop = "default"

    def __init__(
        self,
        num_pages: int,
        *,
        key: str,
        ref: Ref | None = None,
        default: int = 1,
        max_visible_pages: int | None = 7,
        width: Width = "content",
        on_change: ChangeHandler | None = "rerun",
        disabled: bool = False,
        bind: BindOption | None = None,
        persist_state: PersistState | None = None,
    ):
        super().__init__(
            key=key,
            ref=ref,
            num_pages=num_pages,
            default=default,
            max_visible_pages=max_visible_pages,
            width=width,
            on_change=on_change,
            disabled=disabled,
            bind=bind,
            persist_state=persist_state,
        )

    def render(self):
        st.pagination(key=widget_key(), on_change=widget_callback(), **self._st_props("on_change"))
