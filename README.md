# st-components

Build reusable, stateful components in Python with [Streamlit](https://streamlit.io). Each component describes its UI in `render()` and handles interactions through callbacks. Streamlit still runs the script and draws the widgets.

A component can appear twice on the same page. Give each instance a key and it gets its own state, even when both instances use the same widget keys internally.

```python
from st_components import App, Component, State
from st_components.elements import button, columns


class Counter(Component):
    class CounterState(State):
        count: int = 0

    def increment(self):
        self.state.count += 1

    def render(self):
        return button(key="add", on_click=self.increment)(
            f"{self.props.label} ({self.state.count})"
        )


App(
    columns(key="votes")(
        Counter(key="tea", label="Tea"),
        Counter(key="coffee", label="Coffee"),
    )
).render()
```

Save this as `app.py` and run `streamlit run app.py`. Click **Tea** twice. Only its count changes. The [examples](#examples) walk through the same pattern with forms, charts and multipage apps.

**One-minute demo:** Run `python -m st_components.examples 19_review_queue`. Add a note to the report, approve it and reverse the order. The note (widget value) and approval (component state) follow the report. Open the source to see how both cards reuse the same local keys.

## Table of Contents

- [Installation](#installation)
- [Why This Exists](#why-this-exists)
- [Quick Start](#quick-start)
- [Mental Model](#mental-model)
  - [Component](#component)
  - [Element](#element)
  - [Keys](#keys)
- [Onboarding Path](#onboarding-path)
  - [Pattern 1: Simple component with local state](#pattern-1-declare-a-simple-component-with-local-state)
  - [Pattern 2: Callbacks](#pattern-2-callbacks)
  - [Pattern 3: Refs](#pattern-3-use-refs-for-logical-reachability)
  - [Pattern 4: Fragments and scoped re-rendering](#pattern-4-fragments-and-scoped-re-rendering)
  - [Pattern 5: Dynamic rendering from callbacks](#pattern-5-dynamic-rendering-from-callbacks)
- [API Reference](API_REFERENCE.md)
- [App](#app)
- [Theming](#theming)
- [Built-ins](#built-ins)
- [Styling](#styling)
- [Examples](#examples)
- [Usage Guidelines](#usage-guidelines)
  - [Keep keys local and boring](#keep-keys-local-and-boring)
  - [Do not persist state manually](#do-not-persist-state-manually-in-stsession_state)
  - [Think in paths/refs, not instances](#think-in-pathsrefs-not-instances)
- [Non-Goals](#non-goals)
- [Dev](#dev)
- [Contributing](#contributing)
- [License](#license)

## Installation

Requires Python 3.11+ and Streamlit 1.68 or later in the 1.x series. Button sizes and the `date_input` options `quick_select_options`, `enabled_dates` and `disabled_dates` require Streamlit 1.69+.

```bash
pip install st-components
```

### Optional Codex skill

The [st-components skill](skills/st-components/SKILL.md) reads this checkout's API reference, examples and tests. Link it once from the repository root to follow development changes, including local edits. The skill is separate from the Python installation. Use an unused destination and substitute your Codex home if customized.

Windows PowerShell

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
New-Item -ItemType Junction -Path "$HOME/.codex/skills/st-components" -Target (Resolve-Path skills/st-components).Path
```

macOS and Linux

```sh
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
ln -s "$PWD/skills/st-components" "${CODEX_HOME:-$HOME/.codex}/skills/st-components"
```

In a new session, invoke `$st-components` explicitly or let Codex select it for relevant tasks. Use `developing-with-streamlit` alongside it for version-specific native guidance.

### Runtime dependencies

Streamlit runs the app. [modict](https://github.com/B4PT0R/modict) 0.5.1+ (below 0.6) provides JSONPath navigation, typed fields, defaults and attribute access for models such as `State` and `Props`.


**Migrating from 0.6:** Remove the parentheses from `ref.state()` calls. For example, read `self.editor.title.state.output` in a submit callback. The property returns the live state, not a copy.

## Running an app

Run it like a normal Streamlit app:

```bash
streamlit run app.py
```

The library does not replace Streamlit's execution model. It just adds a component layer on top of the usual Streamlit API.

## Why This Exists

As a Streamlit app grows, it can become hard to tell which callbacks write to a session key or which widgets need a unique prefix. A component groups that state, its callbacks and the layout that reads it.

Use local state for one instance, context for a subtree, and shared state for data that several pages need. If you already use React, you will recognize props, children and hooks. The examples introduce each concept through a working Streamlit interaction.

## Quick Start

Run the first example after installation.

```bash
python -m st_components.examples 01_hello
```

The two counters share one class. The framework derives their distinct paths from the parent and the keys you give them. A child button can use the same local key in both instances.

Use the first pair of parentheses for configuration and the second for children. This works for both components and layout elements.

```python
container(key="page", border=True)(
    Header(key="h"),
    Body(key="b"),
)
```

Components that inherit `Component.__init__` also accept positional children, as in `MyComponent(child_a, child_b, key="intro")`. Elements follow their own constructor signatures. For example, `container` accepts only keyword arguments in the first call.

## Mental Model

### `Component`

A `Component` is a stateful unit.

- It has persistent local state.
- Its `render()` method returns Components, Elements, renderable values (anything supported by `st.write`) or tuples of these.
- A new Python instance is created on each rerun, but its state is restored from a `Fiber` stored in `st.session_state`.

### `Element`

An `Element` is a render primitive.

- It renders into a corresponding Streamlit widget
- Its `render()` method returns nothing
- The actual value of the widget, if any, lives in `st.session_state`, accessible via `self.child_key.state.output` from a parent, or `ref.state.output`.
- You can't declare a custom state on it.
- Every Element accepts a `style=` dict for inline styling scoped to that one instance — see [Styling](#styling).

You'll generally use ready-made elements from `st_components.elements` (all streamlit widgets can be found there) and won't have to bother how they are implemented, unless you want to wrap a custom or third-party widget. 

Any Component tree must recursively resolve into a tree of pure Elements. 

### Keys

Keys can be any non-empty string. **Prefer Python identifiers** like `search_box` for easy access via `self.search_box`. For dynamic keys, keep the original string and use `self[key]`.

`self["a.b"]` selects one child; `self.a.b` selects two levels. `self.get_ref("a.b")` is relative, while `self.get_ref("$.a.b")` starts at the App. Use `self.get_ref("['a.b']")` for a literal dotted name.

A path can render only once per cycle; use stable item IDs instead of positions when sorting. Set `key` and `ref` on the parent, not via overrides.

Keys identify a component among its siblings.

- They only need to be unique among siblings, not globally.
- The framework derives full tree paths from the nesting: `app.dashboard.filters.name`.
- Two nodes can both use `key="counter"` safely if they live in different branches.

For nodes that accept an omitted key, the framework uses the class name for a single child and `{ClassName}_{child_index}` for siblings.

```python
# Explicit keys (recommended for stateful widgets and refs)
text_input(key="username", value="Alice")("Username")

# Auto-keys (fine for static layouts)
container()(
    Header(),       # → Header_0
    Sidebar(),      # → Sidebar_1
    Content(),      # → Content_2
)
```

Explicit keys are always preferred when state persistence or ref access matters.

## Onboarding Path

If you're new to the library, this is the shortest useful path:

1. Start with `App`, `Component`, and a few `elements`.
2. Use `self.state` inside components for local UI state.
3. Pipe event handlers to deal with app logic.
4. Navigate children with `self.child_key` — it returns a `Ref` you can read state from.
5. Add typed `State` and `Props` models once the shape stabilizes.

### Pattern 1: Declare a simple component with local state

```python
from st_components import Component
from st_components.elements import button, container, markdown


class Panel(Component):

    def __init__(self, **props):
        super().__init__(**props)
        self.state = dict(open=False)

    def toggle(self):
        self.state.open = not self.state.open

    def render(self):
        return container(key="panel", border=True)(
            button(key="toggle", on_click=self.toggle)(
                "Hide details" if self.state.open else "Show details"
            ),
            markdown(key="body")("Lots of details...") if self.state.open else None
        )
```

This is the preferred place for view state, local mode, and coordination between widgets.

### Pattern 2: Callbacks

Element callbacks support **two signatures**:

- **With value** — `fn(value)` — receives the widget's current output, useful for `on_change` handlers that need the new value.
- **Without value** — `fn()` — called with no arguments, useful for simple `on_click` actions that don't need the widget value.

The framework inspects the callback's signature at render time and adapts automatically. Both styles work for all event props (`on_change`, `on_click`, `on_submit`, `on_select`).

```python
from st_components import Component, State
from st_components.elements import button, text_input

class Form(Component):

    class FormState(State):
        name: str = ""

    # Receives the new value — common for on_change
    def sync_name(self, value):
        self.state.name = value

    # No value needed — common for on_click
    def submit(self):
        print(f"Submitted: {self.state.name}")

    def render(self):
        return (
            text_input(key="name", value=self.state.name,
                       on_change=self.sync_name)("Name"),
            button(key="go", on_click=self.submit)("Submit"),
        )
```

Lambdas work the same way:

```python
# Receives value
on_change=lambda value: state.update(name=value)

# No value
on_click=lambda: state.update(count=state.count + 1)
```

If the callback does nothing except copy the widget value into a state field, use the `sync_state(...)` shortcut:

```python
text_input(
    key="name",
    value=self.state.name,
    on_change=self.sync_state("name"),
)("Name")
```

### Pattern 3: Use refs for logical reachability

Every component is a cursor into the tree. Navigate to any descendant with attribute access — the returned `Ref` lets you read state, override children, or reset the node:

```python
from st_components import App, Component
from st_components.elements import button, container, markdown, text_input


class Counter(Component):

    def __init__(self, **props):
        super().__init__(**props)
        self.state = dict(count=0)

    def increment(self):
        self.state.count += 1

    def render(self):
        return button(key="inc", on_click=self.increment)(
            f"Count: {self.state.count}"
        )


class RefDemo(Component):

    def __init__(self, **props):
        super().__init__(**props)
        self.state = dict(snapshot="")

    def capture(self):
        # Navigate to children by attribute — each returns a Ref
        name_output = self.demo.name.state.output or ""
        count_value = self.demo.counter.state.count
        self.state.snapshot = f"name={name_output}, count={count_value}"

    def render(self):
        return container(key="demo", border=True)(
            text_input(key="name")("Name"),
            Counter(key="counter"),
            button(key="capture", on_click=self.capture)("Read refs"),
            markdown(key="snapshot")(self.state.snapshot or "Nothing captured yet."),
        )


App(RefDemo(key="refs")).render()
```

`self.demo.name` resolves to `Ref("app.refs.demo.name")` — a lightweight path cursor. Use `.state` to read, `ref(*children, **props)` to override, `.reset()` to clear.

You can also create an explicit `Ref()` and pass it via the `ref=` prop — useful when the accessing component is not an ancestor (e.g. a sibling reading another sibling's state via shared parent):

```python
from st_components import Ref

ref = Ref()
text_input(key="name", ref=ref)("Name")

# Later, in a callback:
ref.state.output  # read the widget value
```

### Pattern 4: Fragments and scoped re-rendering

Streamlit reruns the script by default. A scoped fragment lets a widget interaction rerun just one branch.

**Step 1 — Start with two counters.** In the [opening example](#st-components), clicking either button renders both counters. Each keeps its own count.

**Step 2 — Scope one branch.** Keep the `Counter` class and replace the `App` call with this one.

```python
from st_components.elements import fragment

App(
    columns(key="votes")(
        Counter(key="tea", label="Tea"),
        fragment(key="right", scoped=True)(
            Counter(key="coffee", label="Coffee"),
        ),
    )
).render()
```

Clicking **Coffee** now reruns only the right branch. Clicking **Tea** still reruns the full app.

**Step 3 — Auto-refresh.** Read the time inside the child component so each timer tick computes a fresh value. A value computed by the parent would stay fixed until the parent runs again.

```python
from datetime import datetime

from st_components import App, Component
from st_components.elements import fragment, metric


class Clock(Component):
    def render(self):
        return metric(key="time", label="Live", value=datetime.now().strftime("%H:%M:%S"))


App(fragment(key="clock", scoped=True, run_every="2s")(Clock(key="live"))).render()
```

**Step 4 — Nest them.** Fragments nest naturally. Each is an independent re-render boundary:

```python
fragment(key="outer", scoped=True)(
    Controls(key="ctrl"),       # re-renders with outer
    fragment(key="inner", scoped=True, run_every="1s")(
        LiveChart(key="chart"), # re-renders alone every 1s
    ),
)
```

Clicking a control in `outer` re-renders `outer` (including `inner`). But the inner clock ticks on its own without touching `outer` or the rest of the page.

**Step 5 — Named columns.** Use `column(key=...)` so each side of a layout has its own path in the tree:

```python
columns(key="grid")(
    column(key="sidebar")(FilterPanel(key="f")),   # path: grid.sidebar.f
    column(key="main")(DataTable(key="t")),         # path: grid.main.t
)
```

No key collisions, precise scoping, and refs resolve to the exact column.

This is **composable, fine-grained re-render control** — just by placing nodes in the tree.

### Pattern 5: Dynamic rendering from callbacks

Every node in the tree is pilotable from callbacks. The component IS a cursor — navigate children with attribute access, override with `__call__`, reset with `.reset()`.

```python
from st_components import App, Component
from st_components.elements import button, caption, container, fragment, metric


class Dashboard(Component):

    def load(self):
        # Navigate to the node and override its children
        self.page.results(
            metric(key="n", label="Rows loaded", value=1234),
        )

    def reset(self):
        self.page.results.reset()  # back to initial children

    def render(self):
        return container(key="page")(
            fragment(key="results")(
                caption(key="hint")("No data yet."),  # initial content
            ),
            button(key="load", on_click=self.load)("Load data"),
            button(key="reset", on_click=self.reset)("Reset"),
        )


App(Dashboard()).render()
```

How it works:

1. **In `render()`** — `fragment(key="results")` declares a node with initial children.
2. **In the callback** — `self.page.results(children)` stores overrides on the fiber.
3. **On the next rerun** — the node renders the overrides instead of the initial children.
4. **`.reset()`** — clears overrides, node reverts to parent-passed content.

Navigation is fluent — `self.page.results` resolves to the fiber path `app.Dashboard.page.results`. Override props with kwargs: `self.page.card(color="blue")("child")`. Chain freely.

The full navigation API — all expressions return **Ref objects** (lightweight path-based cursors), not Component instances:

```python
self.ref              # Ref to this component
self.parent           # Ref to the parent
self.root             # Ref to the App (tree root)
self.page.results     # Ref to any descendant
self.root.other.node  # absolute path from root
```

A `Ref` is an ephemeral cursor — it holds only a path string and reconstructs itself on every access. The fiber at that path holds the actual state. Use `ref.state` to read, `ref(*children, **props)` to override, `ref.reset()` to clear.

## API Reference

See **[API_REFERENCE.md](API_REFERENCE.md)** for the full reference covering all public APIs:

App, Component, Element, State, Props, Hooks, Context, Ref, Fragment, Slot, Column/Tab, Scoped Rerun, Shared State, Local Storage, Query Params, Streamlit APIs, Flow Helpers, Router/Page, Theming, Elements Catalog, and Custom Element authoring.

---

## App

`App` is the root of every `st-components` application. It manages page config, theming, CSS, render cycles, and app-level state.

### App-level state

Set `app.state` before `render()` to initialize state — it works like a Component's state setter (no-op on subsequent reruns once the fiber exists):

```python
from st_components import App, State
from st_components.elements import container, text_input

class AppState(State):
    user: str = ""
    lang: str = "en"

app = App(page_title="My App")
app.state = AppState()  # initial state, ignored on reruns

app(
    MyLayout(key="layout")
).render()
```

The state is then accessible from anywhere via `get_app().state`.

### Subclassing App

You can subclass `App` and declare a `State` inner class, just like any `Component`. Override `render()` to return the root of your tree:

```python
class MyApp(App):
    class AppState(State):
        user: str = ""
        lang: str = "en"

    def render(self):
        return container(key="main")(
            Header(key="header"),
            Body(key="body"),
        )

MyApp(page_title="My App").render()
```

`render()` is fully overridable — return any Component, Element, Router, or tree of them. The framework infrastructure (page config, styles, routing, rerun control) is handled by the decorator, not by `render()` itself.

You can still use the `App(root)` pattern without subclassing — the default `render()` just returns the child passed at init or via `__call__`.

## Theming

`Theme` holds dual palettes (`light` / `dark`) and shared settings. `color_mode` on `App` selects the active palette.

```python
from st_components import App, Theme, ThemeSection

app = App(
    theme=Theme(
        dark=ThemeSection(
            primaryColor="#2dd4bf",
            backgroundColor="#0f172a",
            textColor="#e2e8f0",
        ),
        dark_sidebar=ThemeSection(backgroundColor="#111827"),
    ),
    color_mode="dark",
    css="body { font-size: 16px; }",
)(MyLayout(key="layout"))  # or pass as first arg: App(MyLayout(...), theme=...)
```

Drop a `ThemeEditorButton` anywhere to tune the theme visually during development, then persist the result with **Save**:

```python
from st_components.builtins import ThemeEditorButton

ThemeEditorButton(key="theme", type="primary")("Edit theme")
```

Theme and CSS changes are applied live. Saved themes persist to `.streamlit/stc-config.toml`.

## Built-ins

`st_components.builtins` provides higher-level helpers built on top of the core model. See the [API Reference](API_REFERENCE.md) for full props and signatures.

### Fragment

`fragment(scoped=True)` wraps children in a `st.fragment()` — an **independent re-render boundary**. Widget interactions inside the fragment only re-run that subtree, not the whole app. Fragments can be nested, each with its own rerun timeline.

```python
container(key="dashboard")(
    fragment(key="sidebar", scoped=True)(
        FilterPanel(key="filters"),
    ),
    fragment(key="main", scoped=True)(
        DataTable(key="table"),
        fragment(key="live", scoped=True, run_every="2s")(
            LiveMetrics(key="metrics"),
        ),
    ),
)
```

By default, `fragment()` groups its children transparently. Use `parallel=True` for independent branches that can run concurrently during a full app render. This option also enables scoped reruns.

```python
columns(key="reports")(
    fragment(key="sales", parallel=True)(SalesReport(key="report")),
    fragment(key="orders", parallel=True)(OrdersReport(key="report")),
)
```

Widget interactions rerun a single fragment sequentially. Give each branch its own component instances and synchronize writes to shared data. Render inside the fragment's own containers. Streamlit disallows writes to outside containers such as `sidebar` and `bottom` from parallel fragments.

### Scoped Rerun

`rerun()` and `wait()` are automatically scoped to the current fragment. Each scoped fragment has its own independent timeline.

```python
from st_components import rerun, wait

rerun()                  # current scope (fragment or app)
rerun(scope="app")       # force full app rerun
rerun(wait=1.5)          # rerun after delay
rerun(wait=False)        # immediate hard rerun
wait(1.5)                # delay next rerun
```

Also available as `App.rerun()` and `App.wait()`.

### Flow helpers

Declarative conditional rendering with **state preservation** — hidden branches keep their fibers alive, unlike a plain `if`.

```python
from st_components.builtins import Conditional, KeepAlive, Case, Switch, Match, Default

# Show/hide with preserved state
Conditional(key="auth", condition=logged_in)(Dashboard(key="dash"), LoginForm(key="login"))
KeepAlive(key="panel", active=show)(HeavyPanel(key="content"))

# Select by index
Case(key="step", case=current_step)(StepOne(key="s1"), StepTwo(key="s2"), StepThree(key="s3"))

# Select by value
Switch(key="view", value=active_tab)(
    Match(key="home", when="home")(HomePage(key="page")),
    Match(key="settings", when="settings")(SettingsPage(key="page")),
    Default(key="fallback")(NotFound(key="page")),
)
```

### Router and Page

Multipage navigation built on `st.navigation`, with pages inside the component path system.

```python
from st_components import App
from st_components.builtins import Router, Page
from st_components.elements import page_link, title

settings = Page(key="settings", nav_title="Settings", url_path="settings")(
    title(key="heading")("Settings")
)
home = Page(key="home", nav_title="Home", default=True)(
    page_link(key="open_settings", page=settings, label="Open settings")
)
App(Router(position="top")(home, settings)).render()
```

Pass the same `Page` instance to `Router` and `page_link`. The link reuses the registered
Streamlit page, including its URL, title and icon. A link can override the label or icon.
Native targets such as file paths and external URLs still work.

Pages accept component instances, factories or file paths. Instantiate component classes
before passing them to a page, for example `Page(key="home")(HomePage(key="root"))`.

#### Shared chrome with `chrome=`

For sidebar / header / footer common to every page, pass a Component class via `chrome=`. The class wraps each rendered page — it receives the page source as `*self.children` and places it wherever it wants:

```python
class AppChrome(Component):
    def render(self):
        return container(key="layout")(
            sidebar(key="sb")(NavLinks(key="nav")),
            container(key="main")(*self.children),  # ← active page renders here
            caption(key="ft")("© 2026"),
        )

App()(
    Router(key="router", chrome=AppChrome)(
        Page(key="home", default=True)(HomePage(key="root")),
        Page(key="settings")(SettingsPage(key="root")),
    )
).render()
```

Path layout: `app.router.chrome.<page>.<source>`. Chrome's own fiber lives at `app.router.chrome` — **page-independent, so chrome state survives navigation between pages**. A global search box, a theme toggle, breadcrumbs with history all just work via local `self.state` without needing `shared_state`. The active page's source still nests under the page key inside chrome, preserving per-page source state isolation.

`chrome=` accepts a `Component` subclass (not an instance — the framework instantiates it for you). It applies to both inline page sources and file-backed pages (those calling `get_app().render_page(...)`).

## Styling

Every Element accepts a `style=` dict. The framework wraps it in a keyed `st.container` (which Streamlit emits as a `.st-key-<scope>` wrapper class) and injects a scoped `<style>` block — rules apply to **this instance only**, never leaking to other elements of the same type.

```python
button(key="cta", type="primary", style={
    "backgroundColor": "tomato",
    "borderRadius": "12px",
    "&:hover": {"transform": "scale(1.05)"},
})("Click me")
```

### Slots

Streamlit elements aren't atomic DOM nodes — a button is `<div><button><p>label</p></button></div>`, an input is wrapped in BaseWeb divs, etc. Each Element class declares named slots mapping to inner CSS selectors, so you target the right node by intent:

| Element family | Default slot | Other slots |
|---|---|---|
| `markdown`, `caption`, `latex` | `text` (the `<p>`) | `root`, `body` (tight wrapper around content) |
| `button` family | `button` | `root`, `label` |
| `text_input`, `number_input`, date inputs | `input` (BaseWeb wrapper) | `root`, `label` |
| `text_area`, `chat_input` | `input` (textarea wrapper) | `root`, `label` |
| `selectbox`, `multiselect` | `select` | `root`, `label` |
| `metric` | `root` | `label`, `value`, `delta` |
| `container`, `columns`, `tabs`, `form`, alerts | `root` | — |

### Three forms of dict keys

| Form | Effect |
|---|---|
| `"backgroundColor": "red"` | CSS property → applied to the **default slot** |
| `"label": {...}` | matches a slot name → rule on that slot |
| `"&:hover": {...}` | CSS selector with `&` (= scope wrapper) — for `:hover`, `:focus-within`, etc. |
| `"& > div": {...}` | descendant selector for advanced cases |

### Reusable styled components

Wrap a styled Element inside your own `Component` class to expose a clean, prop-driven API — same idea as styled-components in React:

```python
class Tag(Component):
    PALETTE = {"green": ("#dcfce7", "#166534"), "red": ("#fee2e2", "#991b1b"), ...}

    def render(self):
        bg, fg = self.PALETTE[self.props.get("color", "green")]
        label = self.children[0] if self.children else ""
        return markdown(key="tag", style={
            "body": {                              # tight wrapper around <p>
                "display": "inline-block",
                "backgroundColor": bg,
                "padding": "0.25rem 0.75rem",
                "borderRadius": "999px",
            },
            "color": fg, "fontSize": "0.8rem",     # default slot = <p>
            "fontWeight": "600", "lineHeight": "1.4", "margin": "0",
        })(label)

Tag(key="t", color="green")("Stable")
```

See [`examples/05_styles.py`](examples/05_styles.py) for a guided tour.

> **Note** — slot selectors target Streamlit's internal DOM (BaseWeb wrappers, `data-testid` attributes). Streamlit doesn't formally guarantee these between versions; pin a known-good Streamlit version for production-critical visuals, and the `&`-relative escape hatch lets you write any CSS selector when needed.

## Examples

Each example shows focused code snippets alongside the live controls. Open **View full example source** to see how the app is built, including shared modules in the multipage examples.

The gallery works with a standard installation. For Plotly, Matplotlib and the PDF viewer, install the optional dependencies with `pip install "streamlit[charts,pdf]"`.

```bash
python -m st_components.examples 01_hello
python -m st_components.examples --list
```

| # | Name | What you learn |
|---|---|---|
| 01 | `01_hello` | Component, State, render — the absolute minimum |
| 02 | `02_state` | Typed State, multi-field state, fiber persistence |
| 03 | `03_callbacks` | on_change receives the value, sync_state shortcut |
| 04 | `04_composition` | Children, nesting, layout, reusable building blocks |
| 05 | `05_styles` | Inline `style=` dict, slot-based targeting, scoped CSS, pseudo-classes |
| 06 | `06_elements` | Catalog of every built-in element wrapper |
| 07 | `07_functional` | @component decorator, use_state, class vs functional |
| 08 | `08_refs` | self.ref, self.parent, self.root, attribute navigation, fiber overrides |
| 09 | `09_hooks` | use_memo, use_effect, use_ref, use_callback, use_previous, use_id |
| 10 | `10_fragments` | fragment, scoped re-rendering, run_every, nested fragments |
| 11 | `11_scoped_rerun` | rerun, wait, independent per-fragment rerun timelines |
| 12 | `12_dynamic_rendering` | self.child navigation, fiber overrides, Ref.parent, column/tab scoping |
| 13 | `13_context` | create_context, Provider, use_context — no prop drilling |
| 14 | `14_flow` | Conditional, KeepAlive, Case, Switch/Match/Default |
| 15 | `15_theming` | ThemeEditorButton, live theme customization |
| 16 | `16_multipage` | Router, Page, chrome wrapper, shared state, file-backed pages |
| 17 | `17_full_data_app` | Multipage data-science app — all features combined |
| 18 | `18_forms_dialogs` | Submit a form, review edits in a dialog, save or cancel |
| 19 | `19_review_queue` | Reorder independent editors without losing notes or approvals |

You can also run files directly: `streamlit run examples/01_hello.py`.

## Usage Guidelines

### Keep keys local and boring

Keys identify siblings inside one branch, not global entities across the whole app.

Good:

- `key="name"`
- `key="filters"`
- `key="save"`

Bad:

- globally namespaced keys everywhere
- encoded hierarchy inside user keys

-> This is already done internally

### Do not persist state manually in `st.session_state`

The framework already does that for you. Reach local state with `self.state`, and reach any child's state via attribute navigation: `self.child_key.state`. For non-hierarchical access, use `get_state(path)`.

If you need custom state shared across several components, declare it once with `app.create_shared_state("my_custom_state", State())` and consume it with `get_shared_state("my_custom_state")`.

### Identify a node by its path and type

A node keeps its fiber across reruns when its resolved path and type both stay the same. The type identifier combines the node kind (Component or Element), Python module and qualified name. This lets Streamlit recreate a class or decorated function on each run while preserving its state.

```python
def render(self):
    if self.state.editing:
        return EditForm(key="panel")
    return ReadOnlyView(key="panel")
```

Switching views here unmounts the previous subtree, runs its cleanups and mounts the new view with fresh state, hooks, overrides and widget keys. A `Ref` addresses the path and will resolve to the new view. Give dynamically generated classes distinct keys if they share the same module and qualified name.

This is why component coordination should preferably use the dedicated API:

- `self.state` for behavior internal to one component
- `self.child_key.state` to read a child's state from a callback
- context for ambient values shared by one subtree
- shared state for app-level coordination
- explicit `Ref()` + `ref=` prop only when you need more explicit or cross-branch reachability (sibling to sibling)

Use `self.state` for values that must survive a rerun. Streamlit can recreate the Python instance on each run.

## Non-Goals

`st-components` is not trying to provide:

- a virtual DOM
- JSX syntax/parser
- a replacement for Streamlit's execution model

It is a structuring layer over Streamlit, not a different frontend runtime.

## Dev

Install with dev dependencies:

```bash
pip install -e ".[dev]"
```

Run the same checks as CI.

```bash
python -m ruff check
python -m pytest -q
```

Tests cover the core component model, elements, hooks, functional components, context, and the examples runner. They run without a live Streamlit server.

## Contributing

Contributions are welcome — don't wait for me to think of everything.

If you have an idea for a new built-in, a missing element wrapper, a hook, a better API surface, or just spotted something odd: open an issue or send a PR. The codebase is small and intentionally kept that way, so it is easy to navigate.

Things that are especially useful:
- bug reports with a minimal reproducible example
- missing element wrappers (anything from the Streamlit docs not yet covered)
- new built-ins for structural patterns you hit repeatedly
- docs improvements — if something was unclear to you, it is unclear to the next person too

## License

MIT
