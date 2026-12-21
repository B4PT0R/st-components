"""
01 - Hello st-components

The simplest possible example: a button that counts clicks.
Introduces: Component, State, render, App.
"""
import st_components as stc
from st_components.elements import button, container, markdown, metric

from examples._source import excerpt, source_view


class Counter(stc.Component):
    """A button that remembers how many times it was clicked."""

    class CounterState(stc.State):
        count: int = 0

    def increment(self):
        self.state.count += 1

    def render(self):
        return button(key="btn", on_click=self.increment, type="primary")(
            f"Clicks: {self.state.count}"
        )


class HelloDemo(stc.Component):
    def render(self):
        return container(key="page")(
            markdown(key="intro")(
                "## Hello st-components\n\n"
                "This is the simplest example: a `Component` with local state.\n\n"
                "- **Component** is the base class for stateful UI building blocks.\n"
                "- **State** declares typed fields with defaults — no `__init__` override needed.\n"
                "- State **persists across reruns** — click the buttons and watch the counts diverge.\n"
                "- Each component has a **key** that identifies it among its siblings."
            ),
            metric(key="label_1", label="Counter A"),
            Counter(key="counter_1"),
            metric(key="label_2", label="Counter B"),
            Counter(key="counter_2"),
            excerpt(
                "counter_code",
                "**Inside `Counter`** the click handler updates the count that `render` reads.",
                Counter,
            ),
            excerpt(
                "instances",
                "**In the parent** each key gives the same component its own count.",
                """
                container(key="page")(
                    Counter(key="counter_1"),
                    Counter(key="counter_2"),
                )
                """,
            ),
            source_view(__file__),
        )


stc.App(HelloDemo(), page_title="01 - Hello").render()
