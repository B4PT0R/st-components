# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog, and this project uses SemVer.

## [Unreleased]

- Initialize sidebar visibility with `visible` and change it across reruns with `ref.handle.show()` and `ref.handle.hide()`.
- Accept a registered `Page` directly in `page_link` for both inline and file-backed pages.
- Expose Streamlit 1.69 button sizes, date presets and date filters. Apps using the defaults remain compatible with Streamlit 1.68.
- Reject wildcard refs while preserving quoted literal keys such as `['*']`.

## [0.7.1] - 2026-12-21

- Fix example 18: Save updates the original form, Cancel preserves it, and the dialog validates the title. Show live source excerpts for each step.

## [0.7.0] - 2026-12-21

### Breaking

- Keys are literal; use `modict.Path` or JSONPath strings for navigation (`$` = App). Special names now use bracket quoting in storage keys, so existing widget state for those names may reset. Requires modict 0.5.1+. Empty keys, duplicate paths and identity overrides now raise errors.

- `Ref.state` is a property. Replace `ref.state()` with `ref.state` for both explicit and navigated refs.

### Added

- Close a dialog from its callbacks with `ref.handle.close()` after updating parent state. See `18_forms_dialogs` (alias `forms_dialogs`).
- Try `python -m st_components.examples 19_review_queue` to see widget values and component state follow stable keys when reordering cards.

### Fixed

- Refresh submitted form fields before invoking the submit callback so refs no longer return previous values.
- Restore parent context and scope lifecycle cleanup to dialog descendants on partial reruns.

## [0.6.0] - 2026-12-21

### Fixed

- Continue effect cleanup and updates after a lifecycle callback fails, then propagate the first error.
- Keep the gallery selector in sync with all public elements, including `column` and `tab`. Explain how to install missing chart dependencies.
- Keep file-backed example pages inside their shared layout when switching pages in Streamlit AppTest.
- Reconstruct data editor edits during callbacks, including deleted rows. Reuse Streamlit's result during rendering.
- Resolve navigated refs against live nodes and handle positional defaults for array-like options.
- Validate URL updates before writing and surface failures. Allow multiple children under a root provider.
- Validate hook counts in both directions. Discard pending effects and previous-value updates when a component render fails.
- Retry failed effects, run sibling effects independently, and clean up hooks on explicit unmount.
- Restore parent props and children after resetting overrides on reused instances and scoped reruns.
- Allow unused function components and their script namespaces to be garbage collected.
- Restore parent providers on fragment reruns and limit lifecycle cleanup to the affected subtree.
- Isolate render stacks per execution and resolve fibers from the active session, including callbacks before a full rerun.

### Added

- Focused snippets alongside interactive examples, with full source available by file.
- Support `fragment(parallel=True)` with scoped reruns and coordinated cleanup.
- Native grid, bottom, skeleton, pagination, Mermaid and ECharts elements.
- Streamlit 1.68 widget options, including persistence, validation and rerun modes.

### Removed

- The obsolete `bokeh_chart` wrapper and demo. Third-party integrations can use custom elements.

### Changed

- Skip empty render results without shifting sibling keys. Schedule delayed reruns using a monotonic clock.
- Identify nodes by path and type. Changing the type at a path remounts the entire subtree and resets its widget values.
- Require Python 3.11+ and Streamlit >=1.68,<2.
- Use `width` instead of `image(use_column_width=...)`. Pass an explicit Matplotlib figure to `pyplot` as a prop or child. Plotly and Vega-Lite now accept explicit options only.
- Require modict 0.5.x and use `default_required` in place of `require_all`.

## [0.5.1] - 2026-06-03

### Fixed

- **Widget outputs now preserve `None` as a real value**. Elements only fall back to their default output prop when the widget value is missing, preventing `None` selections/inputs from being replaced by constructor defaults.
- **Routed wrapper rendering avoids late-bound closure pitfalls** by using an explicit partial wrapper for page body composition.

### Changed

- Added Ruff configuration for the package and cleaned up lint issues, including unused imports and small test helper signatures.

## [0.5.0] - 2026-04-28

### Added

- **Inline styles via `style=` dict on every Element**. Compiled to scoped CSS targeting only that element instance via Streamlit's `.st-key-<scope>` wrapper class — no global leakage. Supports CSS properties (camelCase or kebab), nested selectors with `&` (`:hover`, `:focus-within`), and descendant selectors.
- **Slot system**. Each Element class declares a `_slots` map (logical name → inner CSS selector) and a `_default_slot`. Top-level CSS props on a `button` land on the `button` slot; on a `markdown` they land on the `text` (`<p>`) slot, etc. Slots also act as nested-rule keys: `style={"label": {"fontWeight": "bold"}}` on a `text_input` targets the inner `<label>`. ~30 element families covered (buttons, text/inputs, selects, alerts, metric, …).
- **`Router(chrome=...)`**. A Component class declared as `chrome=` is instantiated by the framework as a per-app layout wrapper around the active page. Chrome's fiber lives at `app.<router>.chrome` — page-independent, so chrome state survives navigation between pages. The active page renders inside `*self.children` of the chrome.
- **New example `05_styles`** (inline styles, slots, pseudo-classes, reusable styled components). Renumbered existing 05–16 to 06–17.
- **Centralized framework-managed prop filtering** via `Element._FRAMEWORK_PROPS` (`{"key", "children", "ref", "style"}`) + `Element._st_props(*element_specific)` helper. Replaces ~50 hand-rolled `self.props.exclude("key", "children", X, "ref")` calls scattered across element files.

### Changed

- **`color_mode` propagates to Streamlit's `theme.base`** even without a custom `Theme=` configured. `app.set_params(color_mode="dark")` now flips the appearance for apps that didn't declare their own theme (previously a silent no-op).
- **Example 17 (`17_full_data_app`)** refactored to use chrome: sidebar and footer declared once in `AppChrome`, not repeated by each page.

### Fixed

- **Encoding on Windows**: `Path.read_text()` / `Path.write_text()` calls in the library and examples now pass `encoding="utf-8"` explicitly. Previously fell back to `cp1252` on Windows-FR locales, mangling UTF-8 sources, CSS, and TOML configs.
- **Scoped rerun from callbacks**: callbacks now capture `rerun_scope` at wrap time so `rerun()` / `wait()` from a fragment-bound widget target the right fragment scope (previously fell through to `"app"`).
- **Fragment-rerun fallback**: `_st_rerun` falls back to a plain rerun when Streamlit rejects `scope="fragment"` after a long `time.sleep()` (e.g., long `wait()` followed by `rerun()`).
- **Defensive `_writable()` around `state.output`**: re-enters `_writable()` for the final output assignment in Element render, in case `fiber.state` was replaced during `render_func()`.

## [0.4.1] - 2026-04-10

### Added

- **`Component.__init__(*children, **props)`**: children can now be passed as positional arguments to `__init__`, removing the need for a `__call__` step when only children are needed. Positional children take priority over the `children` kwarg. `__call__` still works for the two-step JSX-like pattern.
- **`App(*children, **config)`**: App now accepts children as positional args — `App(root, page_title="Demo").render()` replaces the old `App(page_title="Demo")(root).render()`.

### Changed

- **README intro example rewritten**: both vanilla Streamlit and st-components examples now produce the same persistent-greeting behavior. The st-components version no longer uses `try/finally`; the vanilla version now shows the `st.session_state` boilerplate it requires, making the contrast clearer.
- **README instantiation docs updated**: documents both one-step (`MyComponent(child, key="k")`) and two-step (`MyComponent(key="k")(child)`) patterns with guidance on when to use each.
- All examples and docs updated to use the new `App(root, ...)` one-step style.

## [0.4.0] - 2026-04-10

Production hardening, error boundaries, typed exceptions, refactoring, and documentation pass.

### Added

- **Typed exception hierarchy** (`core/errors.py`): 17 exception classes rooted at `StcError`, organized by category (lifecycle, hooks, state, context, config, component definition). All inherit from both `StcError` and the standard Python type (`TypeError`, `RuntimeError`, etc.) so existing `except TypeError` clauses still work.
- **`ErrorBoundary`** built-in component: catches render errors in children, displays a fallback UI (default: `st.error()` + traceback expander), and exposes `state.error` / `state.error_traceback` for programmatic handling. Accepts Component, string, or `callable(error)` as fallback.
- **Input validation**: `App(layout=...)` and `App(initial_sidebar_state=...)` now validate against allowed values. `declare_shared_state()` and `local_storage()` validate that namespace is a `str` and schema is the correct type.
- **430 tests** (up from 310): new test suites for error paths (`test_errors.py`, 93 tests), integration flows (`test_integration.py`, 13 tests), and stress scenarios (`test_stress.py`, 9 tests).

### Changed

- **`_CURRENT_APP` session-scoped**: the App singleton is now stored in `session_state` instead of a module-level global, preventing cross-session interference in multi-user deployments.
- **App `_component_id` stabilized**: fixed to `"App:0"` instead of an incrementing counter, avoiding unnecessary unregister/register cycles on every rerun.
- **Fiber overrides defensive copy**: `Ref.__call__()` and `App.set_params()` now copy the overrides dict before mutation, preventing in-place corruption.
- **`get_state()` consistency**: calling `get_state()` without arguments and no active context now raises `ContextError` (like `set_state()`), instead of silently returning `None`.
- **Robust render cycle cleanup**: `end_render_cycle()` and `_unmount_stale_fibers()` now process all fibers even if individual lifecycle callbacks raise. The first error is re-raised after all work completes.
- **`App.set_params()` refactored**: sentinel-based `_UNSET` pattern replaced by `**kwargs` with data-driven loop. 80 lines reduced to 30.
- **`Page.navigation_props()` / `page_config()`**: verbose if-chains replaced by dict comprehensions.
- **`access.py` streamlined**: `_base_value_key()`, `_widget_revisions()` inlined; `_accepts_value()` simplified; late imports moved to top-level; new `_resolve_or_context()` factoring.
- **`_component_props()` inlined** in `function_component.py`.
- **`_ensure_key` merged into `_auto_key_children`**: single-child case uses class name without index suffix. `to_tuple` renamed `_as_tuple`.
- **All error messages improved**: include class names, fiber paths, expected-vs-actual types, and actionable fix suggestions.

### Documentation

- **Docstring coverage 27% → 70%** on `core/`: module-level docstrings on all files, all public classes and functions documented, internal methods have succinct navigation docstrings.
- **README updated**: Pattern 3 rewritten to use `self.child_key.state()` as primary pattern instead of explicit `Ref()`. Usage guidelines updated to recommend attribute navigation first. Imports added to Pattern 2. TOC anchors fixed.
- **API Reference updated**: Ref section rewritten around attribute navigation. Slot section removed (was referencing non-existent API). ErrorBoundary added to Flow Helpers. Elements Catalog cleaned.

## [0.3.0] - 2026-04-10

Theming fixes, API cleanup, and hardened editor components.

### Fixed

- **Color mode not restored from config**: `color_mode` constructor default (`"light"`) masked the value loaded from `stc-config.toml`. Changed default to `None` so the config cascade works correctly (`session state > fiber override > constructor arg > config.toml > "light"`).
- **Color mode lost across reruns**: resolved `color_mode` is now synced to session state at init, so it persists even when a later `set_theme()` stores the theme in session state (which skips `_load_theme_from_config` and therefore `loaded_mode`).
- **Theme editor rerun inside dialog fragment**: `ThemeEditor.render()` and `CSSEditor` now use the correct rerun strategy — `rerun(wait=False)` for immediate hard rerun from within a `st.dialog` fragment, and deferred flag-based actions for callbacks to avoid Streamlit's "displaying elements in a callback" warning.
- **`_option_index` crash on unknown values**: theme editor selectboxes no longer crash with `ValueError` if a saved value is not in the current options list (falls back to index 0).
- **Duplicate `@staticmethod`** on `App._recall_or` removed.

### Added

- **`codeBackgroundColor`** in theme editor — new color picker in the Colors panel, stored per mode (light/dark) like other palette fields.
- **`App.get_local_store(name)`** — static method to retrieve an existing localStorage namespace (symmetric with `get_shared_state`).
- **`App.clear_local_store(name)`** — static method to delete a localStorage namespace from the browser.

### Changed

- **Cleaned public exports**: `LocalStore`, `QueryParams`, and `get_local_store` are now in `__all__`. Standalone functions (`local_storage`, `clear_local_storage`, `query_params`) removed from top-level exports — use the `App` methods instead. `get_render_target` removed from public API (internal use only).
- **CSSEditor refactored**: `_apply` and `_save` callbacks now set flags (`apply_requested` / `save_requested`) and defer the actual work to `render()`, avoiding fragment rerun warnings.

## [0.2.0] - 2026-04-09

Element authoring toolkit: `element_factory`, context-based widget helpers, and simplified `get_output` API.

### Added

- **`st_components/elements/factory.py`** — new module providing a complete toolkit for authoring custom element wrappers:
  - `element_factory(streamlit_fn, *, child_prop, callback_prop, default_prop, props_schema, spec_prop, spec_type, has_key)` — generates a typed `Element` subclass from a `st.*` callable and a few metadata args. Handles three rendering patterns automatically: plain widgets, single context-manager containers (e.g. `st.expander`), and multi-container functions (e.g. `st.columns`, `st.tabs`) where children are zipped with the returned context managers. The `spec_prop` / `spec_type` parameters control how the spec argument is derived from children count (`"int"` → `len(children)`, `"list"` → `[str(i) for i in range(len(children))]`); `has_key=False` skips the `key=widget_key()` argument for functions that don't accept it.
  - `widget_child(prop_name, default=None)` — returns `props.children[0]` if children are present, otherwise `props.get(prop_name, default)`.
  - `widget_props(*excluded)` — returns all props minus `key`, `children`, `ref`, and any extra names to exclude.
  - `widget_callback(prop_name="on_change")` — reads the named prop from the current render context and wraps it with `callback()`.
  - Re-exports `Element`, `callback`, `widget_key`, `widget_output` for one-stop imports in element modules.

### Changed

- **`get_output(raw)` replaces `get_output_default()`**: the single override hook now receives `raw` (the raw session_state value, or `None` before the widget is first registered). The base implementation returns `raw`. Element subclasses that need a non-`None` initial value override `get_output` and use `self.props.get(prop)` when `raw is None`.
- **`callback(fn)` is now in `core/access.py`** (not `core/__init__.py`); `widget_callback` definition moved from `core/access.py` into `factory.py`.
- `_utils.py` deleted — its content (`widget_child`, `widget_props`, `_props`) merged into `factory.py`.
- All built-in input elements (`checkbox`, `toggle`, `text_input`, `text_area`, `number_input`, `slider`, `select_slider`, `radio`, `selectbox`, `multiselect`, `pills`, `segmented_control`, `feedback`) updated to use the new context-based helpers and `get_output` pattern.

## [0.1.6] - 2026-04-08

Element fiber, unified state API, and API surface cleanup.

### Added

- `ElementFiber` — every rendered `Element` now has a lightweight fiber in `st.session_state` holding its path, widget key, hooks, and a post-processed value cache.
- Hook support in `Element.render()`: `use_effect`, `use_memo`, `use_ref`, `use_callback`, `use_previous`, `use_id`, and `use_context` all work inside custom element subclasses (same rules as in `Component`, except `use_state` which is reserved for functional components).
- `get_state(path_or_ref=None)` — unified state accessor that works for both Elements and Components:
  - for an Element it returns an `ElementState` with a `value` field
  - for a Component it returns its `State` dict
  - returns `None` if the path doesn't resolve to a live fiber
- `ElementState` — a `State` subclass with a single `value` field, returned by `ElementFiber.state`.

### Changed

- **Unified element value storage**: all Streamlit-keyed widget values are now stored under `{path}.raw` (previously `.value`). The `.raw` suffix makes the Streamlit-owned key explicit and leaves `.value` unambiguous as the post-processed accessor via `ElementState.value`.
- **`get_state` replaces `get_element_value` and `get_component_state`**: both old functions still exist for backwards compatibility but the unified `get_state` is now the documented API.
- **`Ref.state()` is now the only state accessor on `Ref`**: `ref.value()` has been removed. Use `ref.state().value` to read an element value through a ref.
- `ElementFiber.state` is a computed modict field that reads from the fiber's cache if set, or falls back to `st.session_state[widget_key]`.
- README and examples updated throughout to use `get_state(...)` and `ref.state().value`.

## [0.1.5] - 2026-04-07

Tree-model and hooks/context stabilization release.

### Added

- Expanded the hook surface with:
  - `use_memo(...)`
  - `use_effect(...)`
  - `use_ref(...)`
  - `use_callback(...)`
  - `use_previous(...)`
  - `use_id(...)`
  - `use_context(...)`
- Added scoped context support with:
  - `create_context(...)`
  - `ContextData`
  - typed `Provider(data=...)` values normalized to the context schema
- Added a dedicated `hooks` example and extended the multipage example to exercise tree-scoped context above `Router(...)`.

### Changed

- Reworked the structural tree model so `App`, `Router`, and `Page` are now real structural components.
- Paths now follow the actual rendered tree and start at the fixed app root key:
  - `app...`
  - multipage paths now use component keys instead of the old `page[...]` namespace layer
- Simplified `App` creation:
  - removed the `root=` prop
  - the app tree is now passed only through `children=` or `App(...)(...)`
- Clarified context semantics:
  - `create_context(...)` remains a free helper suitable for module-level declarations
  - each provider replaces the current scoped context value instead of implicitly merging with the parent scope
- Reworked the README and examples to match the stabilized tree, hooks, and context APIs.

## [0.1.4] - 2026-04-06

API clarification and documentation pass.

### Changed

- Simplified callback semantics across input elements:
  - event handlers now receive only the element payload when the event carries one
  - plain click handlers now receive no injected extra arguments
  - removed callback `args` / `kwargs` plumbing from element APIs to keep the mental model explicit
- Clarified `App` lifecycle and naming:
  - shared state declaration is now exposed as `App.create_shared_state(...)`
  - page rendering now goes through the current app instance via `get_app().render_page(...)`
  - `App.render()` no longer accepts navigation overrides and relies on `Router(...)` props instead
- Tightened the render contract:
  - `Element.render()` is now fully side-effect oriented and does not expose a return-value data channel
  - primitive values are rendered directly through the component tree rather than treated as element return values
- Reworked the README substantially:
  - documented the JSX-like two-step props/children creation pattern
  - expanded `App` constructor and method documentation
  - clarified callbacks, refs, elements, state, props, built-ins, examples, and usage guidelines
- Updated examples and tests to match the simplified callback model and clarified API names.

## [0.1.3] - 2026-04-06

Runtime/value-channel cleanup and feedback primitive expansion.

### Added

- Declarative `spinner(...)` Element for wrapping slow-to-render children.
- Declarative `progress(...)` Element that stores its runtime handle in the element value channel, so it can be reached later through `ref.value()`.
- Runtime helpers for callback-only effects:
  - `show_spinner(...)`
  - `show_progress(...)`
  - `show_balloons()`
  - `show_snow()`
  - `show_toast(...)`
- Expanded `primitives` demo coverage and runtime-oriented examples for feedback/media/layout edge cases.

### Changed

- Clarified and standardized the render contract:
  - `Component.render()` composes and may return Components, Elements, or plain renderable values
  - `Element.render()` performs Streamlit side effects and does not use its return value as a data channel
  - runtime values now flow explicitly through `set_element_value(...)` / `get_element_value(...)`
- Standardized element value storage around the canonical `"{element_path}.value"` key.
- Stateful widget value access and runtime handle access now share the same logical retrieval API:
  - current callback context
  - explicit element path
  - `Ref`
- Reworked the `primitives` example app so the demo components are more self-contained and pedagogical.

## [0.1.2] - 2026-04-05

Python 3.10 compatibility patch.

### Fixed

- Replaced the remaining `tomllib` usage in tests with `toml`, matching the package runtime and avoiding CI/import failures on Python 3.10.

## [0.1.1] - 2026-04-05

First stabilization patch after the initial public release.

### Added

- Package `__version__` export.
- Minimal GitHub Actions CI covering tests, builds, and an installed example-launcher smoke test.

### Changed

- Example runner tests now verify the exposed package version.
- Example apps were manually smoke-tested after installation and in-repo.

## [0.1.0] - 2026-04-05

Initial public release.

### Added

- React-style `Component` model for Streamlit with local state preserved across reruns.
- `Ref` handles plus helper-based access through `get_element_value(...)`, `get_component_state(...)`, and `refresh_element(...)`.
- Shared state support through `App.create_shared_state(...)` and `get_shared_state(...)`.
- Functional components through `@component` and `use_state(...)`.
- Theme and config support on `App`, including runtime theme editing through `ThemeEditor`, `ThemeEditorDialog`, and `ThemeEditorButton`.
- Flow built-ins: `Conditional`, `KeepAlive`, `Case`, `Switch`, `Match`, and `Default`.
- Multipage built-ins: `Router` and `Page`.
- Packaged example launcher via `python -m st_components.examples <name>`.

### Changed

- Standardized callback payloads: if an event carries a useful value, that value is injected into the handler.
- Aligned wrapped element signatures with Streamlit 1.56.0 while keeping `key` and optional `ref` in the framework layer.
- Reorganized `st_components.elements` into subpackages with shared helper/type modules for readability.
- Simplified the public API surface:
  - `st_components` exposes the core primitives
  - `st_components.elements` exposes Streamlit element wrappers
  - `st_components.builtins` exposes higher-level built-ins
- Reworked examples and README for onboarding, with inline source expanders in the example apps.

### Notes

- This is the first tagged release of the project.
