"""
18 - Forms and Dialogs

Minimal patterns for:
- reading a form from its submit callback
- opening/closing a dialog from component state
- confirming with a form inside the dialog
"""
import st_components as stc
from st_components.elements import (
    button,
    caption,
    container,
    dialog,
    form,
    form_submit_button,
    json,
    markdown,
    text_area,
    text_input,
)

from examples._source import source_view


class FormsDialogsDemo(stc.Component):
    class S(stc.State):
        draft = None
        saved = None
        error: str = ""

    def review(self):
        fields = self.page.editor
        title = (fields.title.state.output or "").strip()
        notes = (fields.notes.state.output or "").strip()

        if not title:
            self.state.error = "Title is required."
            return

        self.state.draft = {"title": title, "notes": notes}
        self.state.error = ""

    def close_dialog(self):
        self.dismiss_dialog()
        self.page.confirm.handle.close()

    def dismiss_dialog(self):
        self.state.draft = None

    def save(self):
        fields = self.page.confirm.form
        self.state.saved = {
            "title": (fields.title.state.output or "").strip(),
            "notes": (fields.notes.state.output or "").strip(),
        }
        self.close_dialog()

    def render_editor(self):
        return form(key="editor", clear_on_submit=False)(
            text_input(key="title")("Title"),
            text_area(key="notes", height=120)("Notes"),
            form_submit_button(key="submit", type="primary", on_click=self.review)(
                "Review"
            ),
        )

    def render_confirm_dialog(self):
        draft = self.state.draft
        if draft is None:
            return None

        return dialog(
            key="confirm",
            title="Confirm",
            on_dismiss=self.dismiss_dialog,
        )(
            form(key="form", clear_on_submit=False)(
                text_input(key="title", value=draft.get("title", ""))("Title"),
                text_area(key="notes", value=draft.get("notes", ""), height=120)("Notes"),
                form_submit_button(key="save", type="primary", on_click=self.save)(
                    "Save"
                ),
            ),
            button(key="cancel", on_click=self.close_dialog)("Cancel"),
        )

    def render(self):
        return container(key="page")(
            markdown(key="intro")(
                "## Forms and dialogs\n\n"
                "The form submit callback reads fields through structural refs, then "
                "component state decides whether the dialog is rendered. Buttons inside "
                "the dialog close it through its handle."
            ),
            self.render_editor(),
            caption(key="error")(self.state.error),
            json(key="saved", body=self.state.saved or {}),
            self.render_confirm_dialog(),
            source_view(__file__),
        )


stc.App(FormsDialogsDemo(key="demo"), page_title="18 - Forms and Dialogs").render()
