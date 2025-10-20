"""Sales performance dashboard page with dynamic period filters."""

from __future__ import annotations

import dash
import pandas as pd
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

from dash_app.dependencies import data_gateway
from dash_app.utils import (
    build_empty_figure,
    coerce_optional_int,
    format_currency,
    format_number,
)


dash.register_page(__name__, path="/sales", name="فروش")


def layout() -> html.Div:
    return dbc.Container(
        fluid=True,
        className="px-0",
        children=[dcc.Loading(html.Div(id="sales-content"), type="circle")],
    )


@dash.callback(Output("sales-content", "children"), Input("filters-store", "data"))
def _render_sales(filters: dict[str, int | None] | None) -> list[html.Component]:
    filters = filters or {}
    year = coerce_optional_int(filters.get("year"))
    month = coerce_optional_int(filters.get("month"))

    dataset = data_gateway.get_sales_dataset(year=year, month=month)

    category = dataset["category"].copy()
    if not category.empty:
        category["MonthLabel"] = category["OrderMonth"].dt.strftime("%Y-%m")

    salesperson = dataset["salesperson"].copy()

    category_fig = _build_category_figure(category)
    salesperson_fig = _build_salesperson_figure(salesperson)
    salesperson_table = _build_salesperson_table(salesperson)

    return [
        dbc.Row(
            [
                dbc.Col(dcc.Graph(figure=category_fig), lg=8, xs=12),
                dbc.Col(dcc.Graph(figure=salesperson_fig), lg=4, xs=12),
            ],
            className="gy-4",
        ),
        dbc.Row(
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader("جزئیات عملکرد کارشناس فروش"),
                        dbc.CardBody(salesperson_table),
                    ],
                    className="shadow-sm",
                )
            )
        ),
    ]


def _build_category_figure(category: pd.DataFrame) -> go.Figure:
    if category.empty:
        return build_empty_figure("درآمد ماهانه بر اساس گروه محصول", "درآمد (USD)")

    figure = px.area(
        category,
        x="MonthLabel",
        y="Revenue",
        color="Category",
        title="درآمد ماهانه بر اساس گروه محصول",
    )
    figure.update_layout(
        xaxis_title="ماه",
        yaxis_title="درآمد (USD)",
        legend_title="گروه محصول",
        template="plotly_dark",
        margin={"l": 40, "r": 40, "t": 60, "b": 60},
    )
    return figure


def _build_salesperson_figure(salesperson: pd.DataFrame) -> go.Figure:
    if salesperson.empty:
        return build_empty_figure("کارایی تیم فروش", "درآمد (USD)")

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=salesperson["SalesPerson"],
            y=salesperson["Revenue"],
            name="درآمد",
            marker_color="#6c5ce7",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=salesperson["SalesPerson"],
            y=salesperson["Orders"],
            name="تعداد سفارش",
            yaxis="y2",
            mode="lines+markers",
            marker_color="#00cec9",
        )
    )
    figure.update_layout(
        title="کارایی تیم فروش",
        xaxis_title="کارشناس فروش",
        yaxis_title="درآمد (USD)",
        yaxis2={
            "title": "تعداد سفارش",
            "overlaying": "y",
            "side": "right",
            "showgrid": False,
        },
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.25, "xanchor": "center", "x": 0.5},
        template="plotly_dark",
        margin={"l": 40, "r": 60, "t": 60, "b": 120},
    )
    return figure


def _build_salesperson_table(salesperson: pd.DataFrame) -> html.Component:
    if salesperson.empty:
        return html.P("داده‌ای برای نمایش وجود ندارد.")

    header = html.Thead(
        html.Tr(
            [
                html.Th("کارشناس فروش"),
                html.Th("درآمد"),
                html.Th("تعداد سفارش"),
                html.Th("میانگین ارزش سفارش"),
            ]
        )
    )

    rows = []
    for _, row in salesperson.iterrows():
        orders = int(row["Orders"])
        avg_order = row["Revenue"] / orders if orders else 0
        rows.append(
            html.Tr(
                [
                    html.Td(row["SalesPerson"]),
                    html.Td(format_currency(row["Revenue"])),
                    html.Td(format_number(orders)),
                    html.Td(format_currency(avg_order)),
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
