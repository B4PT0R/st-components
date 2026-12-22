---
name: st-components
description: Develop, explain, debug and review B4PT0R/st-components and apps built with st_components (stc.App, stc.Component, @stc.component), including pages, forms, editors and custom element integrations. Use whenever working in these projects, even if the request omits the framework name. Pair with developing-with-streamlit for native behavior. Plain Streamlit without this framework and unrelated React components are outside scope.
---

# st-components

**Target the current development tree**, including uncommitted changes. Keep business policy in the app. Framework contributions should serve other apps too, cover standard Streamlit behavior or enable clean custom integration.

## Read the living documentation

Use the project's Python from the directory of the target app. The guide reads the actual checkout without importing the app. It lists topics without arguments, extracts one or more sections and locates definitions, examples and tests. Substitute the skill directory if installed elsewhere.

```powershell
$guide = "$HOME/.codex/skills/st-components/scripts/guide.py"
python $guide
python $guide "Ref and Navigation" --symbol Ref.reset_widget
python $guide "Router / Page" --symbol page_link
python $guide --readme "Onboarding Path"
```

- Resolve the working tree from the linked skill's repository or `--repo PATH`. Check branch, local edits and tracking status. If freshness is in question, compare with the upstream ref when available. Preserve local changes. Do not silently switch branches or overwrite work.
- Read the matching section and inspect the implementation and one relevant example or test before relying on behavior. Current source and reproducible behavior take precedence over older prose. For an inconsistency, identify intended behavior from tests and the request. The script's hits include mentions, so inspect the surrounding code.
- If the application resolves site-packages, test against the checkout using a process-local import path (see [verification](references/verification.md)). Installed releases are a deployment check. Avoid redesigning around an older release. If no checkout is accessible, identify the missing source and label any installed-version findings as provisional.
- Load **developing-with-streamlit** alongside this skill for Streamlit work. Run its discovery for the app interpreter and follow the topic routing in the bundled skill. Apply native semantics through the framework's matching abstractions. See [native integration](references/native.md).

## Choose the relevant route

| Task | Read here | Guide topics and working examples |
|---|---|---|
| Compose UI, state, callbacks, hooks, keys | [Component model](references/components.md) | Component, State, Hooks, Context, Column / Tab · 01–04, 07, 09, 13 |
| Forms, dialogs, stale widgets, refs | [Interaction recipes](references/interactions.md) | Ref and Navigation, Access API · 08, 12, 18, 19 |
| Navigation, persistence, reruns | [App and execution](references/app.md) | Router / Page, Shared State, Local Storage, Query Params, Flow Helpers, Fragment, Scoped Rerun · 10, 11, 14, 16, 17 |
| Styles, new elements, Streamlit upgrades | [Native integration](references/native.md) | Theming, Inline Styles, Elements Catalog, Writing Custom Elements, Streamlit APIs · 05, 06, 15 |
| Framework internals, regressions, tests, app integration | [Verification](references/verification.md) | Fiber (Internals), relevant symbols and tests |

## Default mental model

Build the tree in Python. Let `App` and the elements render it. Components describe UI, elements bridge imperative calls, and Streamlit drives execution. A component object may be recreated on every run. Durable local state is tied to a path and node type. Read widget results in callbacks. Keep state near its owner, lift it only to share it. Avoid adding abstractions when composition, a callback or a named child already suffices.

```python
import st_components as stc
from st_components.elements import button

@stc.component
def Counter(props):
    state = stc.use_state(count=0)

    def increment():
        state.count += 1

    return button(key="increment", on_click=increment)(f"{props.label} ({state.count})")

stc.App(Counter(key="orders", label="Orders")).render()
```
