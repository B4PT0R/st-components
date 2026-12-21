from typing import Any, Literal

import streamlit as st

from ...core import Element, Ref
from ..factory import widget_child
from ..prop_types import IconPosition, Width


class page_link(Element):
    def __init__(
        self,
        page: Any = None,
        *,
        key: str,
        ref: Ref | None = None,
        label: str | None = None,
        icon: str | None = None,
        icon_position: IconPosition = "left",
        help: str | None = None,
        disabled: bool = False,
        use_container_width: bool | None = None,
        width: Width = "content",
        query_params: Any | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            page=page,
            ref=ref,
            label=label,
            icon=icon,
            icon_position=icon_position,
            help=help,
            disabled=disabled,
            use_container_width=use_container_width,
            width=width,
            query_params=query_params,
        )

    def render(self):
        st.page_link(widget_child("page"), **self._st_props("page"))


class logo(Element):
    def __init__(
        self,
        image: Any = None,
        *,
        key: str,
        ref: Ref | None = None,
        size: Literal["small", "medium", "large"] = "medium",
        link: str | None = None,
        icon_image: Any | None = None,
        icon_size: Literal["small", "medium", "large"] | int | None = None,
    ):
        Element.__init__(
            self,
            key=key,
            image=image,
            ref=ref,
            size=size,
            link=link,
            icon_image=icon_image,
            icon_size=icon_size,
        )

    def render(self):
        st.logo(widget_child("image"), **self._st_props("image"))
