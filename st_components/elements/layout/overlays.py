from typing import Literal

import streamlit as st

from ...core import Element, Ref, render, set_context
from ...core.context import ctx
from ...core.rerun import check_rerun
from ...core.store import fragment_render_cycle
from ..factory import render_handle
from ..prop_types import DialogWidth, DismissBehavior, Width, WidthWithoutContent


class DialogHandle:
    """Request a full rerun from inside a dialog callback."""

    def __init__(self):
        self._close_requested = False

    def close(self) -> None:
        """Call after updating the parent so it no longer renders this dialog."""
        self._close_requested = True


class dialog(Element):
    def __init__(
        self,
        title: str = "",
        *,
        key: str | None = None,
        ref: Ref | None = None,
        width: DialogWidth = "small",
        dismissible: bool = True,
        icon: str | None = None,
        on_dismiss: DismissBehavior = "ignore",
        position: Literal["left", "center", "right"] = "center",
    ):
        Element.__init__(
            self,
            key=key,
            title=title,
            ref=ref,
            width=width,
            dismissible=dismissible,
            icon=icon,
            on_dismiss=on_dismiss,
            position=position,
        )

    def render(self):
        title = self.props.get("title", "")
        on_dismiss = self.props.get("on_dismiss", "ignore")
        handle = self.state.handle = DialogHandle()
        dismiss_callback = (lambda: on_dismiss()) if callable(on_dismiss) else None

        @st.dialog(
            title,
            **self._st_props("title", "on_dismiss"),
            on_dismiss=dismiss_callback if callable(on_dismiss) else on_dismiss,
        )
        @ctx.bind
        def body():
            # Streamlit ignores rerun() inside callbacks. Consume once on the fragment rerun.
            if handle._close_requested:
                handle._close_requested = False
                st.rerun()
                return
            with fragment_render_cycle(self._fiber_key), set_context(rerun_scope=self._fiber_key):
                for child in self.children:
                    render(child)
                check_rerun(scope=self._fiber_key)

        body()


class chat_message(Element):
    def __init__(
        self,
        name: Literal["user", "assistant", "ai", "human"] | str = "assistant",
        *,
        key: str | None = None,
        ref: Ref | None = None,
        avatar: str | None = None,
        width: Width = "stretch",
    ):
        Element.__init__(self, key=key, name=name, ref=ref, avatar=avatar, width=width)

    def render(self):
        handle = st.chat_message(self.props.get("name", "assistant"), **self._st_props("name"))
        self.state.handle = handle
        with render_handle(handle, self._fiber_key):
            for child in self.children:
                render(child)


class status(Element):
    def __init__(
        self,
        label: str = "",
        *,
        key: str | None = None,
        ref: Ref | None = None,
        expanded: bool = False,
        state: Literal["running", "complete", "error"] = "running",
        width: WidthWithoutContent = "stretch",
        type: Literal["default", "compact", "step"] = "default",
    ):
        Element.__init__(
            self, key=key, label=label, ref=ref, expanded=expanded, state=state, width=width, type=type
        )

    def render(self):
        handle = st.status(self.props.get("label", ""), **self._st_props("label"))
        self.state.handle = handle
        with render_handle(handle, self._fiber_key):
            for child in self.children:
                render(child)
