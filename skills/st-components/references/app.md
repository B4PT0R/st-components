# App, state lifetime and execution

## Choose where information lives

| Lifetime | API | Decision |
|---|---|---|
| One mounted component | self.state or use_state | Draft, selection, toggle. Raise to the nearest common owner if siblings need it. |
| Subtree | create_context, Provider, use_context | Share a context definition via a module. Supply ContextData defaults, wrap children with Context.Provider(key=..., data=...)(...), read the nearest value. Context defines reach, not durable storage. |
| App session | app.create_shared_state("workspace", WorkspaceState), stc.get_shared_state("workspace") | Declare before app.render. Accepts a State class or instance. Declaration reuses existing state. Clear user-specific values when changing accounts. |
| Browser | LocalStore, app.create_local_store, stc.get_local_store | Typed preferences across visits. Account for hydration and browser availability. Avoid private credentials and authorization decisions here. |
| URL | QueryParams passed as App(query_params=...), app.params | Typed shareable state. For a single widget inspect native bind support and the generated key. Give each parameter one writer. |
| Durable business records | Application storage | Reload after write, enforce permissions and handle stale reads. Keep independent of UI state. |

## Routes

See example 16 including shared.py and views/report_page.py. Define one App. Router is its sole direct child, optionally wrapped in single-child context providers. Put global configuration on App. Page takes exactly one source, an instantiated component, a factory returning a node, or a file path. For inline pages give stable explicit URL paths, with one default page. Distinguish navigation title/icon from browser page configuration.

```python
import st_components as stc
from st_components.builtins import Page, Router
from st_components.elements import page_link, title

report = Page(key="report", nav_title="Report", url_path="report")(
    title(key="heading")("Report")
)
home = Page(key="home", nav_title="Home", default=True)(
    page_link(key="open", page=report)
)
stc.App(Router(position="top")(home, report)).render()
```

Pass the very same registered Page object to page_link. Its title and icon can be inherited or overridden. Native link targets also work. Derive routes and menus from the same authorized list and enforce access on reads and writes. Hidden navigation alone does not restrict access.

A file-backed page calls `stc.get_app().render_page(ReportPage(key="root"))`. Shared layout goes in `Router(chrome=AppChrome)`, a component class placing `*self.children`. Chrome lives above the page-specific path and can retain state across navigation. Inspect `App._render_routed_root` when debugging refs. Avoid guessing an absolute path.

## Execution boundaries

- Plain conditional omission lets the subtree unmount. For intentional fiber retention use KeepAlive(active=...) with one child, Conditional(condition=...) with one or two, Case(case=...) for an index, or Switch(value=...) with Match(when=...) and at most one Default. Keep distinct stable keys for branches. Native widget persistence and framework retention are separate concerns. Exercise hide and restore.
- ErrorBoundary handles child render exceptions. A fallback can accept the error. Handle expected callback validation and persistence errors explicitly. Keep technical traces out of end-user messages.
- `fragment(key="g")` groups elements. `fragment(key="live", scoped=True, run_every="5s")(LivePanel(key="panel"))` gives independent reruns. Put recalculation inside LivePanel so it runs on refresh. Avoid polling loops. Parallel fragments can overlap on full runs. Avoid racing shared writes. Rendering into unrelated containers needs careful review.
- Widget callbacks normally precede rerendering. For an explicit refresh use `from st_components.core.rerun import rerun, wait`. These follow the captured scope. `rerun(scope="app")` updates outside a fragment. App.rerun defaults to app scope. `wait(delay)` alone schedules no rerun. Immediate interruption and deferred reruns behave differently. See examples 10 and 11.

Inspect `core/app.py`, `core/provider.py`, `core/store.py`, `elements/layout/fragment.py` and `builtins/flow.py` under st_components.
