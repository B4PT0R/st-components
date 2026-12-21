"""
Fragment element — grouping with optional scoped re-rendering.

Transparent by default (like React Fragment).  When ``scoped=True``,
wraps children in ``st.fragment()`` for independent re-rendering.

Supports fiber overrides via ``self.ref.path(children)`` from callbacks.
"""

import streamlit as st

from ...core.base import Element, _auto_key_children, render as render_child
from ...core.context import KEY, ctx, set_context
from ...core.store import fragment_render_cycle, register_parallel_fragment


class fragment(Element):
    """Group children, optionally inside a Streamlit fragment.

    ::

        fragment(key="workers", parallel=True)(chart)            # scoped and concurrent
        fragment(key="grp")(child_a, child_b)                    # transparent
        fragment(key="live", scoped=True, run_every="2s")(chart)  # scoped
    """

    def __init__(
        self,
        *,
        key: str | None = None,
        scoped: bool = False,
        parallel: bool = False,
        run_every: str | int | float | None = None,
    ):
        Element.__init__(self, key=key, scoped=scoped, parallel=parallel, run_every=run_every)

    def _render_decorator(self, render_func):
        """Custom decorator: creates a fiber (for overrides) + wraps in st.fragment if scoped."""

        def decorated():
            _auto_key_children([self])
            element_path = KEY(self.key)
            self._prepare_fiber(element_path)

            parallel = self.props.get("parallel", False)
            if not (self.props.get("scoped") or parallel):
                # Transparent — render children directly
                with set_context(key=self.key, component=self):
                    render_func()
                return

            # Scoped — wrap in st.fragment for independent reruns
            run_every = self.props.get("run_every")
            done = register_parallel_fragment() if parallel else None

            initial = True

            @ctx.bind
            def run_scoped():
                nonlocal initial
                from ...core.rerun import check_rerun

                try:
                    with (
                        fragment_render_cycle(element_path),
                        set_context(key=self.key, component=self, rerun_scope=element_path),
                    ):
                        if not initial:
                            self._apply_overrides()
                        initial = False
                        render_func()
                        check_rerun(scope=element_path)
                finally:
                    if done is not None:
                        done.set()

            try:
                st.fragment(key=element_path, run_every=run_every, parallel=parallel)(run_scoped)()
            except BaseException:
                # A rejected decorator or failed dispatch never starts the worker.
                if done is not None:
                    done.set()
                raise

        decorated._decorated = True
        return decorated

    def render(self):
        for child in self.children:
            render_child(child)
