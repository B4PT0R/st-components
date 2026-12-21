# Multipage example

```bash
streamlit run examples/16_multipage/app.py
```

This example demonstrates the multipage API around `Router`:

- `App(Router(...)(Page(...), Page(...)))` declares the whole multipage app as a single root tree.
- `Router` contains only `Page` children and is responsible for wiring `st.navigation(...)`.
- `Router(chrome=AppChrome)` places the active page inside a shared layout. The sidebar and footer stay mounted when switching pages.
- `Page(...)(OverviewPage(key="root"))` declares an inline page from an instantiated component.
- `Page(...)("views/report_page.py")` declares a file-backed page that Streamlit executes directly. It still renders inside the Router's chrome via `get_app().render_page(...)`.
- a lightweight `Provider` is mounted above the router so both pages, including the file-backed one, can read the same ambient context.
- `App(page_title=..., page_icon=..., layout=...)` configures the shared web page envelope for the app.
- `nav_title` and `nav_icon` configure the navigation label and icon for each page.
- `app.create_shared_state("workspace", WorkspaceState())` gives the sidebar and both pages access to the same workspace for this session.
- `WorkspaceSidebar` is the reusable component instantiated once inside `AppChrome`, not in each page.
- `get_shared_state("workspace")` is consumed inside the sidebar and the page bodies.

What to try:

1. Edit the sidebar fields on the overview page.
2. Switch to the report page and verify that the sidebar kept the same values (driven by the shared state, not by the chrome fiber).
3. Increment the shared visits counter from the sidebar on one page.
4. Switch pages and verify that the updated value followed you.
5. Edit the local note and leave the page. The router unmounts that page, so its local note resets when you return. Store a draft in shared state if it should survive navigation.

Files:

- `examples/16_multipage/app.py`: entrypoint, router, chrome, and inline page.
- `examples/16_multipage/views/report_page.py`: file-backed page.
- `examples/16_multipage/shared.py`: shared state schema, sidebar component, and `AppChrome` wrapper.
