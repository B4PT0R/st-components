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

from examples._source import excerpt, source_view


class FormsDialogsDemo(stc.Component):
    class S(stc.State):
        draft = None
        saved = None
        error: str = ""

    @staticmethod
    def read_fields(fields):
        return {
            "title": (fields.title.state.output or "").strip(),
            "notes": (fields.notes.state.output or "").strip(),
        }

    def review(self):
        draft = self.read_fields(self.page.editor)
        if not draft["title"]:
            self.state.error = "Title is required."
            return

        self.state.draft = draft
        self.state.error = ""

    def close_dialog(self):
        self.dismiss_dialog()
        self.page.confirm.handle.close()

    def dismiss_dialog(self):
        self.state.draft = None

    def save(self):
        saved = self.read_fields(self.page.confirm.form)
        if not saved["title"]:
            self.page.confirm.error("Title is required.")
            return

        self.state.saved = saved
        self.page.editor.title.reset_widget()
        self.page.editor.notes.reset_widget()
        self.close_dialog()

    def render_editor(self):
        saved = self.state.saved or {}
        return form(key="editor", clear_on_submit=False)(
            text_input(key="title", value=saved.get("title", ""))("Title"),
            text_area(key="notes", value=saved.get("notes", ""), height=120)("Notes"),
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
            caption(key="error")(""),
            button(key="cancel", on_click=self.close_dialog)("Cancel"),
        )

    def render(self):
        return container(key="page")(
            markdown(key="intro")(
                "## Forms and dialogs\n\n"
                "Enter a title and notes, then click **Review**. Edit them in the dialog. "
                "**Save** updates both the editor and the JSON. **Cancel** discards only the dialog edits."
            ),
            self.render_editor(),
            caption(key="error")(self.state.error),
            markdown(key="result")("### Last saved values"),
            json(key="saved", body=self.state.saved or {}),
            self.render_confirm_dialog(),
            excerpt(
                "review_code",
                "### Review: copy the submitted fields\n\n"
                "The two forms use the same field names. Their parent refs tell them apart.",
                self.read_fields, self.review,
            ),
            excerpt(
                "save_code",
                "### Save: refresh the original form\n\n"
                "Changing a default alone does not replace a widget’s current value. "
                "`reset_widget()` makes each field read its new default on the next render.",
                self.save, self.render_editor,
            ),
            excerpt(
                "close_code",
                "### Cancel: discard the draft\n\n"
                "Cancel calls `close_dialog()` without saving. The × button calls `dismiss_dialog()` directly.",
                self.close_dialog, self.dismiss_dialog,
            ),
            source_view(__file__),
        )


stc.App(FormsDialogsDemo(key="demo"), page_title="18 - Forms and Dialogs").render()
