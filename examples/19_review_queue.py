"""Reorder two copies of the same editor without moving their local state."""
from st_components import App, Component, State
from st_components.elements import button, caption, container, markdown, text_input

from examples._source import source_view


class Review(Component):
    class S(State):
        approved: bool = False

    def toggle(self):
        self.state.approved = not self.state.approved

    def render(self):
        return container(key="card", border=True)(
            markdown(key="title")(f"### {self.props.title}"),
            text_input(key="note")("Review note"),
            button(key="action", on_click=self.toggle)(
                "Reopen" if self.state.approved else "Approve"
            ),
        )


class Queue(Component):
    class S(State):
        newest_first: bool = False

    def reverse(self):
        self.state.newest_first = not self.state.newest_first

    def render(self):
        items = [("report", "Quarterly report"), ("budget", "Travel budget")]
        if self.state.newest_first:
            items.reverse()
        return container(key="queue")(
            markdown(key="heading")("## Review queue"),
            caption(key="hint")("Add a note, approve the first item, then reverse the order."),
            button(key="sort", on_click=self.reverse)("Reverse order"),
            *(Review(key=slug, title=title) for slug, title in items),
            source_view(__file__),
        )


App(Queue(key="reviews"), page_title="Review queue").render()
