from pathlib import Path

from st_components import Component, get_app, get_shared_state, use_context
from st_components.elements import (
    caption,
    columns,
    container,
    info,
    json,
    markdown,
    metric,
    text_area,
    title,
)
from examples._source import excerpt, project_source

from shared import AppModeContext


class ReportPage(Component):

    def __init__(self, **props):
        super().__init__(**props)
        self.state = dict(
            notes="This file is executed by Streamlit through st.Page(...).",
        )

    def render(self):
        workspace = get_shared_state("workspace")
        app_mode = use_context(AppModeContext)
        snapshot = {
            "page_type": "file-backed page",
            "notes": self.state.notes,
            "app_mode": dict(app_mode),
            "shared_state": dict(workspace),
        }

        return container(key="page")(
            title(key="title")("Report page"),
            caption(key="caption")(
                "This page lives in examples/16_multipage/views/report_page.py and ends with get_app().render_page(...)."
            ),
            info(key="info")(
                "This file-backed page renders inside the same `AppChrome` as the overview page — "
                "the Router applies its chrome to file-backed pages too (via `get_app().render_page(...)`)."
            ),
            columns(key="metrics")(
                metric(key="team", label="Shared team", value=workspace.team),
                metric(key="focus", label="Shared focus", value=workspace.focus),
                metric(key="visits", label="Shared visits", value=workspace.visits),
                metric(key="mode", label="Page source", value="file"),
                metric(key="app_mode", label="Context mode", value=app_mode.mode),
            ),
            text_area(
                key="note",
                value=self.state.notes,
                height=140,
                on_change=self.sync_state("notes"),
            )("File page notes"),
            markdown(key="body")(
                "Change the team in the sidebar, then switch to Overview. Both pages read "
                "`workspace.team`. The notes above belong to `ReportPage` alone."
            ),
            json(key="snapshot")(snapshot),
            excerpt(
                "report_code",
                "The report reads the same workspace and context as Overview. "
                "`render_page` places it inside the shared layout.",
                """
                class ReportPage(Component):
                    def render(self):
                        workspace = get_shared_state("workspace")
                        app_mode = use_context(AppModeContext)
                        return columns(key="metrics")(
                            metric(key="team", label="Shared team", value=workspace.team),
                            metric(key="app_mode", label="Context mode", value=app_mode.mode),
                        )

                get_app().render_page(ReportPage(key="root"))
                """,
            ),
            project_source(
                Path(__file__).resolve().parents[1], "views/report_page.py", "app.py", "shared.py",
            ),
        )


get_app().render_page(ReportPage(key="root"))
