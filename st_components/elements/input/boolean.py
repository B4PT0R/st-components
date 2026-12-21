import streamlit as st

from ...core import Element, Ref
from ...core.access import widget_key
from ..factory import widget_callback, widget_child, widget_props
from ..prop_types import (
    BindOption,
    ChangeHandler,
    LabelVisibility,
    PersistState,
    Width,
)


class checkbox(Element):
    _default_output_prop = "value"
    _slots = {"root": "", "label": "label"}
    _default_slot = "root"

    def __init__(
        self,
        label: str | None = None,
        value: bool = False,
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        width: Width | None = "content",
        bind: BindOption | None = None,
        wrap: bool | None = None,
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            ref=ref,
            value=value,
            help=help,
            on_change=on_change,
            disabled=disabled,
            label_visibility=label_visibility,
            width=width,
            bind=bind,
            wrap=wrap,
            persist_state=persist_state,
        )

    def render(self):
        st.checkbox(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )


class toggle(Element):
    _default_output_prop = "value"
    _slots = {"root": "", "label": "label"}
    _default_slot = "root"

    def __init__(
        self,
        label: str | None = None,
        value: bool = False,
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        width: Width | None = "content",
        bind: BindOption | None = None,
        wrap: bool | None = None,
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            ref=ref,
            value=value,
            help=help,
            on_change=on_change,
            disabled=disabled,
            label_visibility=label_visibility,
            width=width,
            bind=bind,
            wrap=wrap,
            persist_state=persist_state,
        )

    def render(self):
        st.toggle(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )
