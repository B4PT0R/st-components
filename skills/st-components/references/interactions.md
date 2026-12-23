# Events, forms and dialogs

Follow examples 03, 08, 12 and 18. Inspect `core/access.py`, `core/refs.py` and tests/native_streamlit.py. Trace the event from the displayed widget to the callback, then the next render.

## Values and refs

- `sidebar(visible=False)` starts hidden. Keep it mounted and call `ref.handle.show()` or `ref.handle.hide()` from callbacks. Read `ref.handle.visible` for the current state. The initial prop is ignored on subsequent renders. Hiding skips children and hides the entire native sidebar, so keep a control outside it. See example 06.

- Supply a callable. A handler with a positional parameter receives the current widget output, including when that parameter has a default. In a loop use `lambda *, item_id=row.id: select(item_id)` to bind a constant, or `lambda value, *, item_id=row.id: update(item_id, value)`. Avoid accidental capture of the button's bool. Use `self.sync_state("name")` for a simple copy.
- Prefer relative named children, e.g. `self.editor.title.state.output`. Include intermediate containers, named columns and tabs. Attribute names may collide with real methods and fields. `self["a.b"]` targets one literal child, `self.a.b` targets two levels. `self.get_ref("a.b")` is relative, `self.get_ref("$.a.b")` starts at the app. Quote literal special keys. A ref points to one node.
- Use `ref = stc.Ref()` and `ref=ref` on a target for cross-branch access or layouts determined by a subclass. Read after binding, typically in a callback. An unbound ref raises. A resolved path without a live fiber can have no state. `ref.state` is a property. Treat element output as read-only. `widget_output(ref)` from st_components.core.access exposes raw data including modict.MISSING for unregistered widgets. Preserve valid None, False, 0 and empty values.
- `ref(*children, **props)` installs persistent overrides on a mounted target. Key and ref cannot be overridden. `ref.reset()` clears overrides. `ref.reset_widget()` retires the native widget identity so that its next initialization takes the new default. For a structural change prefer declaring the new subtree from state.

## Form inside a dialog

1. Collect submitted values in the form submit callback. The framework refreshes the form fields before invoking it. Use `form_submit_button` for submit-time callbacks. For live dependencies reconsider batching.
2. Keep committed data separate from a draft. Open the dialog by setting a parent condition. Validate again inside the dialog. On invalid input preserve the draft and show a useful error within the dialog.
3. For an edit that should propagate back, update the source of truth then call `reset_widget()` on affected original inputs. On cancellation leave their values intact. For a new persisted record that should stay open, retain its assigned ID and rebuild navigation from fresh records before looking up its position.
4. For an explicit close inside a dialog, clear the parent condition and call `dialog_ref.handle.close()`. For native dismissal use `on_dismiss` to clear the condition. Keep these paths distinct. Verify that the next rerun does not reopen the modal.

Check save, cancel, native dismissal, invalid submit, reopen, two consecutive edits and record switches. A test that checks only a saved variable can miss a stale widget. Assert the visible value on the parent too.
