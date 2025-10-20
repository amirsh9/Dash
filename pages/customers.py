"""Customer insights dashboard page with dynamic filters."""

from __future__ import annotations

import dash
import pandas as pd
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

from dash_app.dependencies import data_gateway
from dash_app.utils import (
    build_empty_figure,
    coerce_optional_int,
    format_currency,
    format_number,
)


dash.register_page(__name__, path="/customers", name="مشتریان")


def layout() -> html.Div:
    return dbc.Container(
        fluid=True,
        className="px-0",
        children=[dcc.Loading(html.Div(id="customers-content"), type="circle")],
    )


@dash.callback(Output("customers-content", "children"), Input("filters-store", "data"))
def _render_customers(filters: dict[str, int | None] | None) -> list[html.Component]:
    filters = filters or {}
    year = coerce_optional_int(filters.get("year"))
    month = coerce_optional_int(filters.get("month"))

    dataset = data_gateway.get_customer_dataset(year=year, month=month)

    cohorts = dataset["cohorts"].copy()
    if not cohorts.empty:
        cohorts["MonthLabel"] = cohorts["OrderMonth"].dt.strftime("%Y-%m")

    top_customers = dataset["top_customers"].copy()

    cohort_fig = _build_cohort_figure(cohorts)
    revenue_fig = _build_revenue_figure(cohorts)
    top_customers_table = _build_top_customers_table(top_customers)

    return [
        dbc.Row(
            [
                dbc.Col(dcc.Graph(figure=cohort_fig), lg=6, xs=12),
                dbc.Col(dcc.Graph(figure=revenue_fig), lg=6, xs=12),
            ],
            className="gy-4",
        ),
        dbc.Row(
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader("پرمشتری‌ترین خریداران"),
                        dbc.CardBody(top_customers_table),
                    ],
                    className="shadow-sm",
                )
            ),
            className="gy-4",
        ),
    ]


def _build_cohort_figure(cohorts: pd.DataFrame) -> go.Figure:
    if cohorts.empty:
        return build_empty_figure("روند جذب و حفظ مشتری", "تعداد مشتری")

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=cohorts["MonthLabel"],
            y=cohorts["NewCustomers"],
            name="مشتریان جدید",
            marker_color="#0984e3",
        )
    )
    figure.add_trace(
        go.Bar(
            x=cohorts["MonthLabel"],
            y=cohorts["ReturningCustomers"],
            name="مشتریان تکراری",
            marker_color="#fdcb6e",
        )
    )
    figure.update_layout(
        barmode="stack",
        title="روند جذب و حفظ مشتری",
        xaxis_title="ماه",
        yaxis_title="تعداد مشتری",
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.2, "xanchor": "center", "x": 0.5},
        template="plotly_dark",
        margin={"l": 40, "r": 40, "t": 60, "b": 80},
    )
    return figure


def _build_revenue_figure(cohorts: pd.DataFrame) -> go.Figure:
    if cohorts.empty:
        return build_empty_figure("درآمد ماهانه مشتریان", "درآمد (USD)")

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=cohorts["MonthLabel"],
            y=cohorts["Revenue"],
            mode="lines+markers",
            name="درآمد",
            marker_color="#e17055",
        )
    )
    figure.update_layout(
        title="درآمد ماهانه مشتریان",
        xaxis_title="ماه",
        yaxis_title="درآمد (USD)",
        template="plotly_dark",
        margin={"l": 40, "r": 40, "t": 60, "b": 80},
    )
    return figure


def _build_top_customers_table(top_customers: pd.DataFrame) -> html.Component:
    if top_customers.empty:
        return html.P("داده‌ای برای نمایش وجود ندارد.")

    header = html.Thead(
        html.Tr(
            [
                html.Th("شناسه مشتری"),
                html.Th("نام"),
                html.Th("درآمد دوره"),
                html.Th("تعداد سفارش"),
                html.Th("آخرین خرید"),
            ]
        )
    )

    rows = []
    for _, row in top_customers.iterrows():
        last_order = row["LastOrderDate"]
        rows.append(
            html.Tr(
                [
                    html.Td(row["CustomerID"]),
                    html.Td(row["CustomerName"]),
                    html.Td(format_currency(row["Revenue"])),
                    html.Td(format_number(int(row["Orders"]))),
                    html.Td(last_order.strftime("%Y-%m-%d") if pd.notna(last_order) else "—"),
                ]
            )
        )

    body = html.Tbody(rows)

    return dbc.Table(
        [header, body],
        bordered=False,
        hover=True,
        responsive=True,
        className="table-dark table-striped align-middle",
    )
