"""Factory for creating the Dash application instance."""

from __future__ import annotations

from pathlib import Path

import dash
import dash_bootstrap_components as dbc
import pandas as pd
from dash import Dash, Input, Output, dcc, html

from .dependencies import data_gateway
from .utils import GREGORIAN_MONTHS_FA


def create_app() -> Dash:
    """Instantiate the Dash application with shared layout components."""
    external_stylesheets = [dbc.themes.CYBORG, dbc.icons.FONT_AWESOME]
    pages_path = Path(__file__).resolve().parent.parent / "pages"

    overview_dataset = data_gateway.get_overview_dataset()
    monthly_full = overview_dataset["monthly"]
    available_years = sorted(monthly_full["OrderMonth"].dt.year.unique(), reverse=True)
    if not available_years:
        available_years = [pd.Timestamp.today().year]
    filter_year_default = int(available_years[0])
    filter_month_default = "all"

    year_options = [{"label": "همه‌ی سال‌ها", "value": "all"}] + [
        {"label": str(int(year)), "value": int(year)} for year in available_years
    ]
    month_options = [{"label": "همه‌ی ماه‌ها", "value": "all"}] + [
        {"label": label, "value": month} for month, label in GREGORIAN_MONTHS_FA.items()
    ]

    app = Dash(
        __name__,
        use_pages=True,
        suppress_callback_exceptions=True,
        external_stylesheets=external_stylesheets,
        title="AdventureWorks Executive Dashboards",
        pages_folder=str(pages_path),
    )
    app.server.config["DATA_GATEWAY"] = data_gateway

    registered_pages = list(dash.page_registry.values())
    home_path = next((page["path"] for page in registered_pages if page["path"] == "/"), registered_pages[0]["path"])

    navigation_options = [
        {"label": page["name"], "value": page["path"]} for page in registered_pages
    ]

    nav_links = dbc.Nav(
        [
            dbc.NavLink(
                page["name"],
                href=page["path"],
                active="exact",
                className="px-3",
            )
            for page in registered_pages
        ],
        pills=True,
        justified=False,
        className="justify-content-end",
    )

    app.layout = dbc.Container(
        fluid=True,
        className="p-4",
        children=[
            dcc.Location(id="url"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            [
                                html.H2("AdventureWorks 2022", className="mb-0"),
                                html.P("مدیریت عملکرد و عملیات", className="text-muted"),
                            ]
                        ),
                        md=8,
                    ),
                    dbc.Col(
                        nav_links,
                        md=4,
                        className="d-none d-md-flex align-items-center",
                    ),
                    dbc.Col(
                        dcc.Dropdown(
                            id="navigation-dropdown",
                            options=navigation_options,
                            value=home_path,
                            clearable=False,
                        ),
                        xs=12,
                        className="d-md-none mt-3",
                    ),
                ],
                align="center",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            dbc.Label("سال گزارش"),
                            dcc.Dropdown(
                                id="filter-year",
                                options=year_options,
                                value=filter_year_default,
                                clearable=False,
                            ),
                        ],
                        md=3,
                        xs=12,
                        className="mt-4",
                    ),
                    dbc.Col(
                        [
                            dbc.Label("ماه"),
                            dcc.Dropdown(
                                id="filter-month",
                                options=month_options,
                                value=filter_month_default,
                                clearable=False,
                            ),
                        ],
                        md=3,
                        xs=12,
                        className="mt-4",
                    ),
                ],
                className="g-3",
            ),
            dbc.Row(dbc.Col(dash.page_container, className="mt-4")),
            dcc.Store(id="data-refresh-trigger"),
            dcc.Store(id="filters-store", data={"year": filter_year_default, "month": None}),
        ],
    )

    @app.callback(
        Output("navigation-dropdown", "value"),
        Output("url", "pathname"),
        Input("navigation-dropdown", "value"),
        Input("url", "pathname"),
    )
    def _sync_navigation(dropdown_value: str | None, pathname: str | None) -> tuple[str, str]:
        """Keep dropdown selection and current route aligned without dependency cycles."""
        triggered_id = dash.callback_context.triggered_id  # type: ignore[attr-defined]
        current_path = pathname or home_path
        if triggered_id == "navigation-dropdown" and dropdown_value:
            # Dropdown changed; navigate to selected page.
            return dropdown_value, dropdown_value

        # URL changed (initial load or nav link); align dropdown with the new path.
        matching = next(
            (option["value"] for option in navigation_options if option["value"] == current_path),
            home_path,
        )
        return matching, matching

    @app.callback(
        Output("filters-store", "data"),
        Input("filter-year", "value"),
        Input("filter-month", "value"),
    )
    def _update_filters(
        selected_year: int | str | None, selected_month: int | str | None
    ) -> dict[str, int | None]:
        year_value = (
            None
            if selected_year in (None, "", "all")
            else int(selected_year)
        )
        month_value = (
            None
            if selected_month in (None, "", "all")
            else int(selected_month)
        )
        return {"year": year_value, "month": month_value}

    return app
