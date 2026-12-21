from typing import Any, Iterable, Literal

import streamlit as st

from ...core import Element, Ref
from ...core.access import widget_key
from ...core.errors import RenderError
from ..factory import widget_callback, widget_props
from ..prop_types import ChangeHandler, Width


class data_editor(Element):
    def __init__(
        self,
        data: Any | None = None,
        *,
        key: str,
        ref: Ref | None = None,
        width: Width | None = "stretch",
        height: int | str | None = "auto",
        use_container_width: bool | None = None,
        hide_index: bool | None = None,
        column_order: Iterable[str] | None = None,
        column_config: Any | None = None,
        num_rows: Literal["fixed", "dynamic", "add", "delete"] = "fixed",
        disabled: bool | Iterable[str | int] = False,
        on_change: ChangeHandler | None = None,
        row_height: int | None = None,
        placeholder: str | None = None,
        alt: str | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            data=data,
            ref=ref,
            width=width,
            height=height,
            use_container_width=use_container_width,
            hide_index=hide_index,
            column_order=column_order,
            column_config=column_config,
            num_rows=num_rows,
            disabled=disabled,
            on_change=on_change,
            row_height=row_height,
            placeholder=placeholder,
            alt=alt,
        )

    @staticmethod
    def _resolve_output(data, editing_state):
        from modict import MISSING

        if editing_state is None or editing_state is MISSING:
            return data
        try:
            import pyarrow as pa
            from streamlit import dataframe_util
            from streamlit.elements.widgets.data_editor import (
                DataEditorSerde,
                _apply_dataframe_edits,
                determine_dataframe_schema,
            )
        except ImportError as exc:
            raise RenderError(
                "Cannot reconstruct data_editor edits with the installed Streamlit version."
            ) from exc
        data_format = dataframe_util.determine_data_format(data)
        data_df = dataframe_util.convert_anything_to_pandas_df(data, ensure_copy=True)
        arrow_table = pa.Table.from_pandas(data_df)
        dataframe_schema = determine_dataframe_schema(data_df, arrow_table.schema)
        if isinstance(editing_state, str):
            editing_state = DataEditorSerde().deserialize(editing_state)
        # Row deletion creates a new frame, even when cell edits were in place.
        data_df = _apply_dataframe_edits(data_df, editing_state, dataframe_schema)
        return dataframe_util.convert_pandas_df_to_data_format(data_df, data_format)

    def _data(self):
        # Callbacks run before the next render, without a current component.
        return self.children[0] if self.children else self.props.data

    def get_output(self, raw):
        return self._resolve_output(self._data(), raw)

    def _output_after_render(self):
        # Streamlit has already applied the edits. Only pre-render callbacks
        # need to reconstruct them from the raw session state.
        return self._edited_data

    def render(self):
        self._edited_data = st.data_editor(
            self._data(),
            key=widget_key(),
            on_change=widget_callback(),
            **widget_props("data", "on_change"),
        )
