from pathlib import Path

from st_components import App, Component, get_shared_state, use_context
from st_components.builtins import Page, Router
from st_components.elements import (
    caption,
    columns,
    container,
    info,
    json,
    markdown,
    metric,
    page_link,
    text_input,
    title,
)

from examples._source import excerpt, project_source
from shared import AppChrome, AppModeContext, AppModeData, WorkspaceState


class OverviewPage(Component):

    def __init__(self, **props):
        super().__init__(**props)
        self.state = dict(note="Inline pages can live next to the entrypoint.")

    def render(self):
        workspace = get_shared_state("workspace")
        app_mode = use_context(AppModeContext)
        snapshot = {
            "page_type": "inline component page",
            "note": self.state.note,
            "app_mode": dict(app_mode),
            "shared_state": dict(workspace),
        }

        return container(key="page")(
            title(key="title")("st-components multipage example"),
            caption(key="caption")(
                "The entrypoint passes the Report page to Overview. The link below uses that same Page instance."
            ),
            info(key="info")(
                "Use the top navigation to switch between this inline page and the file-backed report page. "
                "The sidebar comes from the Router's `chrome=AppChrome` wrapper — declared once, "
                "applied around every page. The pages themselves no longer need to instantiate it."
            ),
            columns(key="metrics")(
                metric(key="team", label="Shared team", value=workspace.team),
                metric(key="focus", label="Shared focus", value=workspace.focus),
                metric(key="visits", label="Shared visits", value=workspace.visits),
                metric(key="mode", label="Page source", value="inline"),
                metric(key="app_mode", label="Context mode", value=app_mode.mode),
            ),
            text_input(
                key="note",
                value=self.state.note,
                on_change=self.sync_state("note"),
            )("Inline page note"),
            markdown(key="body")(
                "Change the team in the sidebar, then open Report. Both pages read the same "
                "workspace, while each keeps its own note in `self.state`."
            ),
            page_link(
                key="report_link",
                page=self.props.report,
                label="Open the file-backed report page",
                icon=":material/open_in_new:",
            ),
            excerpt(
                "state_code",
                "Overview reads the team from shared state and the app mode from context.",
                """
                workspace = get_shared_state("workspace")
                app_mode = use_context(AppModeContext)
                columns(key="metrics")(
                    metric(key="team", label="Shared team", value=workspace.team),
                    metric(key="app_mode", label="Context mode", value=app_mode.mode),
                )
                """,
            ),
            json(key="snapshot")(snapshot),
            excerpt(
                "chrome_code",
                "`AppChrome` puts the active page between the sidebar and the footer.",
                AppChrome.render,
            ),
            excerpt(
                "router_code",
                "The router accepts a component for Overview and a file path for Report. "
                "Register the shared workspace before rendering either page.",
                """
                report = Page(key="report", nav_title="Report")("views/report_page.py")
                app = App(
                    AppModeContext.Provider(key="app_mode_scope", data=AppModeData(mode="multipage-demo"))(
                        Router(position="top", chrome=AppChrome)(
                            Page(key="overview", nav_title="Overview", default=True)(
                                OverviewPage(key="root", report=report)
                            ),
                            report,
                        )
                    ),
                )
                app.create_shared_state("workspace", WorkspaceState())
                app.render()
                """,
            ),
            project_source(Path(__file__).parent, "app.py", "shared.py", "views/report_page.py"),
        )

report = Page(key="report", nav_title="Report", nav_icon=":material/description:")(
    "views/report_page.py"
)
app = App(
    AppModeContext.Provider(key="app_mode_scope", data=AppModeData(mode="multipage-demo"))(
        Router(position="top", chrome=AppChrome)(
            Page(key="overview", nav_title="Overview", nav_icon=":material/home:", default=True)(
                OverviewPage(key="root", report=report)
            ),
            report,
        )
    ),
    page_title="st-components multipage example",
    page_icon=":material/dashboard:",
    layout="wide",
)
app.create_shared_state("workspace", WorkspaceState())
app.render()
