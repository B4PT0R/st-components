from collections.abc import Iterable, Mapping
from datetime import date, time, timedelta
from typing import Any, Literal

import streamlit as st

from ...core import Element, Ref
from ...core.access import widget_key
from ..factory import optional_props, widget_callback, widget_child, widget_props
from ..prop_types import (
    BindOption,
    ChangeHandler,
    LabelVisibility,
    PersistState,
    Width,
    WidthWithoutContent,
)


DateValue = date | str
DateFilter = DateValue | Iterable[DateValue]
DatePreset = DateValue | tuple[DateValue, DateValue]


class date_input(Element):
    _slots = {"root": "", "input": '[data-baseweb="input"]', "label": "label"}
    _default_slot = "input"

    def __init__(
        self,
        label: str | None = None,
        value: Any = "today",
        min_value: date | Any | None = None,
        max_value: date | Any | None = None,
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        format: str = "YYYY/MM/DD",
        quick_select_options: Mapping[str, DatePreset] | Literal[False] | None = None,
        disabled_dates: DateFilter | None = None,
        enabled_dates: DateFilter | None = None,
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        width: WidthWithoutContent | None = "stretch",
        bind: BindOption | None = None,
        required: bool = False,
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            value=value,
            min_value=min_value,
            max_value=max_value,
            ref=ref,
            help=help,
            on_change=on_change,
            format=format,
            **optional_props(
                quick_select_options=quick_select_options,
                disabled_dates=disabled_dates,
                enabled_dates=enabled_dates,
            ),
            disabled=disabled,
            label_visibility=label_visibility,
            width=width,
            bind=bind,
            required=required,
            persist_state=persist_state,
        )

    def render(self):
        st.date_input(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )


class time_input(Element):
    _slots = {"root": "", "input": '[data-baseweb="input"]', "label": "label"}
    _default_slot = "input"

    def __init__(
        self,
        label: str | None = None,
        value: time | str | None = "now",
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        step: int | timedelta = timedelta(seconds=900),
        width: WidthWithoutContent | None = "stretch",
        bind: BindOption | None = None,
        required: bool = False,
        format: Literal["12h", "24h", "localized"] = "24h",
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            value=value,
            ref=ref,
            help=help,
            on_change=on_change,
            disabled=disabled,
            label_visibility=label_visibility,
            step=step,
            width=width,
            bind=bind,
            required=required,
            format=format,
            persist_state=persist_state,
        )

    def render(self):
        st.time_input(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )


class color_picker(Element):
    _slots = {"root": "", "label": "label"}
    _default_slot = "root"

    def __init__(
        self,
        label: str | None = None,
        value: str | None = None,
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        width: Width | None = "content",
        bind: BindOption | None = None,
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            value=value,
            ref=ref,
            help=help,
            on_change=on_change,
            disabled=disabled,
            label_visibility=label_visibility,
            width=width,
            bind=bind,
            persist_state=persist_state,
        )

    def render(self):
        st.color_picker(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )


class datetime_input(Element):
    _slots = {"root": "", "input": '[data-baseweb="input"]', "label": "label"}
    _default_slot = "input"

    def __init__(
        self,
        label: str | None = None,
        value: Any = "now",
        min_value: Any | None = None,
        max_value: Any | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        help: str | None = None,
        on_change: ChangeHandler | None = None,
        format: str = "YYYY/MM/DD",
        step: int | timedelta = timedelta(seconds=900),
        disabled: bool = False,
        label_visibility: LabelVisibility = "visible",
        width: WidthWithoutContent | None = "stretch",
        bind: BindOption | None = None,
        required: bool = False,
        persist_state: PersistState | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            label=label,
            value=value,
            min_value=min_value,
            max_value=max_value,
            ref=ref,
            help=help,
            on_change=on_change,
            format=format,
            step=step,
            disabled=disabled,
            label_visibility=label_visibility,
            width=width,
            bind=bind,
            required=required,
            persist_state=persist_state,
        )

    def render(self):
        st.datetime_input(
            widget_child("label", ""),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("label", "on_change"),
        )
