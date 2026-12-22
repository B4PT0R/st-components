# Build and compose

Read the corresponding guide sections and the closest example. Import the runtime as `import st_components as stc`, leaf widgets and layouts from `st_components.elements`, flow, routing, boundaries and theme editors from `st_components.builtins`. Check their actual exports. `stc.App` is the component root, distinct from Streamlit's server API.

## Choosing the shape

- Return a subtree from a helper for stateless composition with no new path. Use `@stc.component` with exactly one positional props parameter for a reusable function with its own identity, children and hooks. Define it at module scope. Use a class for named callbacks, lifecycle methods, reusable methods, typed state or specialization. Subclass `Element` for the imperative bridge only.
- Construct a node, then supply children in a second call. A component may return a node, multiple siblings or None. Forward wrapper children with `*self.children` or `*props.children`. Don't call a child's render method yourself. A widget call constructs an object. Read its output through a ref or callback.
- Prefer the shortest declaration that expresses the desired ownership. Props flow down and callback props send changes up. Use inherited components for a real extension point. Keep persistence and validation testable outside rendering.

```python
import st_components as stc
from st_components.elements import caption, container, text_input

class Search(stc.Component):
    class SearchState(stc.State):
        query: str = ""

    def render(self):
        return container(key="body")(
            text_input(key="query", value=self.state.query,
                       on_change=self.sync_state("query"))("Search"),
            caption(key="summary")(self.state.query or "All results"),
        )

stc.App(Search(key="catalog")).render()
```

Inner subclasses of `stc.State` and `stc.Props` are autodetected by type. Give mutable defaults a per-instance factory such as `modict.factory(list)` from `from modict import modict`. Initialize from props once in `component_did_mount` when needed. After mounting, mutate fields or use `self.set_state(query="")` to merge. A positional state object or dict passed to set_state replaces state. Assigning `self.state = ...` is for initialization before mount.

## Identity and layout

A path and node type determine continuity. Stable, nonempty string keys are local to the parent. Auto keys depend on position. Use explicit keys for dynamic siblings, refs, forms, editable records and components that move. Use a record ID across sorting and filtering. Changing an ancestor key or replacing the node type remounts the branch. A label change alone is a poor reset mechanism. Distinguish the logical key from the generated Streamlit widget key.

`columns(key="grid", spec=[1, 2])(column(key="left")(...), column(key="right")(...))` creates named paths. Keep one immediate child per column and group several controls inside it. Use `tab(key="details", label="Details")` under `tabs`. Bare children get intermediate scopes like `col_0` or `tab_0`. The hosts own those handles. Exercise column and tab inside their parents in galleries. Prefer horizontal containers for rows that should wrap.

## Hooks and lifecycle

- `state = stc.use_state(count=0, ready=False)` returns live component state. Multiple calls share the owning component's state. Use one declaration. Keep hook order and count stable, including across early returns. Move conditional hook users into child components. Elements manage their own state.
- `use_ref(initial).current` is a persistent mutable cell. `stc.Ref()` locates a node. `use_id()` identifies a hook position. `use_previous(x)` observes the previous successful render.
- For `use_memo`, `use_callback` and `use_effect`, omitted deps mean every render, [] means once per mount, and explicit deps are compared for changes. Choose comparable immutable values, avoiding mutable aliases, ambiguous DataFrame equality and stale closures. Effects can return cleanup, run after successful rendering and clean up before replacement or unmount. Put one-shot writes in event handlers.
- `component_did_update(prev_state)` tracks state changes after the render cycle. It is not a general props-change event. Use `component_did_unmount` for teardown. No assumption of continuous Python instance identity between runs.

Check `core/base.py`, `core/hooks.py`, `core/function_component.py` under st_components and tests for functional components, lifecycle and fiber identity.
