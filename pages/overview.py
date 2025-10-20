"""Executive overview dashboard page with responsive period filters."""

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
    format_percentage,
)


dash.register_page(__name__, path="/", name="نمای کلی")


def _build_kpi_card(title: str, value: str, subvalue: str, icon: str) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(className=f"fa {icon} fa-2x text-secondary mb-3"),
                html.H4(value, className="card-title"),
                html.H6(title, className="card-subtitle mb-2"),
                html.Small(subvalue, className="text-muted"),
            ]
        ),
        className="shadow-sm h-100",
    )


def layout() -> html.Div:
    return dbc.Container(
        fluid=True,
        className="px-0",
        children=[
            dcc.Loading(html.Div(id="overview-content"), type="circle"),
        ],
    )


@dash.callback(Output("overview-content", "children"), Input("filters-store", "data"))
def _render_overview(filters: dict[str, int | None] | None) -> list[html.Component]:
    filters = filters or {}
    year = coerce_optional_int(filters.get("year"))
    month = coerce_optional_int(filters.get("month"))

    dataset = data_gateway.get_overview_dataset(year=year, month=month)
    kpis = dataset["kpis"]

    monthly = dataset["monthly"].copy()
    if not monthly.empty:
        monthly["MonthLabel"] = monthly["OrderMonth"].dt.strftime("%Y-%m")

    territory = dataset["territory"]
    products = dataset["top_products"]

    revenue_fig = _build_revenue_orders_figure(monthly)
    territory_fig = (
        _build_territory_figure(territory)
        if not territory.empty
        else build_empty_figure("درآمد بر اساس منطقه فروش", "درآمد (USD)")
    )
    products_fig = (
        _build_products_figure(products)
        if not products.empty
        else build_empty_figure("۱۰ محصول برتر از نظر درآمد", "درآمد (USD)")
    )

    kpi_cards = dbc.Row(
        [
            dbc.Col(
                _build_kpi_card(
                    "درآمد دوره انتخابی",
                    format_currency(kpis["revenue_ytd"]),
                    f"رشد نسبت به سال قبل: {format_percentage(kpis['revenue_growth'])}",
                    "fa-chart-line",
                ),
                md=3,
                sm=6,
                xs=12,
            ),
            dbc.Col(
                _build_kpi_card(
                    "تعداد سفارش",
                    format_number(kpis["orders_ytd"]),
                    f"رشد نسبت به سال قبل: {format_percentage(kpis['order_growth'])}",
                    "fa-shopping-cart",
                ),
                md=3,
                sm=6,
                xs=12,
            ),
            dbc.Col(
                _build_kpi_card(
                    "میانگین ارزش سفارش",
                    format_currency(kpis["average_order_value"]),
                    "بر اساس دوره انتخابی",
                    "fa-dollar-sign",
                ),
                md=3,
                sm=6,
                xs=12,
            ),
            dbc.Col(
                _build_kpi_card(
                    "هزینه‌های جانبی",
                    format_currency(kpis["side_costs_ytd"]),
                    f"سهم حمل و نقل: {format_currency(kpis['freight_ytd'])}",
                    "fa-balance-scale",
                ),
                md=3,
                sm=6,
                xs=12,
            ),
        ],
        className="gy-3",
    )

    charts_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(figure=revenue_fig), lg=6, xs=12),
            dbc.Col(dcc.Graph(figure=territory_fig), lg=3, xs=12),
            dbc.Col(dcc.Graph(figure=products_fig), lg=3, xs=12),
        ],
        className="gy-4",
    )

    return [kpi_cards, charts_row]


def _build_revenue_orders_figure(monthly: pd.DataFrame) -> go.Figure:
    if monthly.empty:
        return build_empty_figure("روند درآمد و سفارش‌ها", "درآمد (USD)")

    figure = go.Figure()
    figure.add_bar(
        x=monthly["MonthLabel"],
        y=monthly["Orders"],
        name="تعداد سفارش",
        marker_color="#17a2b8",
        opacity=0.6,
        yaxis="y2",
    )
    figure.add_trace(
        go.Scatter(
            x=monthly["MonthLabel"],
            y=monthly["Revenue"],
            mode="lines+markers",
            name="درآمد",
            marker_color="#ffc107",
            line={"width": 3},
        )
    )
    figure.update_layout(
        title="روند درآمد و سفارش‌ها",
        xaxis_title="ماه",
        yaxis_title="درآمد (USD)",
        yaxis2={
            "title": "تعداد سفارش",
            "overlaying": "y",
            "side": "right",
            "showgrid": False,
        },
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.2, "xanchor": "center", "x": 0.5},
        margin={"l": 40, "r": 40, "t": 60, "b": 80},
        template="plotly_dark",
    )
    return figure


def _build_territory_figure(territory: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=territory["Revenue"],
            y=territory["Territory"],
            orientation="h",
            marker_color="#6c5ce7",
        )
    )
    figure.update_layout(
        title="درآمد بر اساس منطقه فروش",
        xaxis_title="درآمد (USD)",
        yaxis_title="منطقه",
        margin={"l": 140, "r": 30, "t": 60, "b": 40},
        template="plotly_dark",
    )
    return figure


def _build_products_figure(products: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=products["Revenue"],
            y=products["ProductName"],
            orientation="h",
            marker_color="#00b894",
        )
    )
    figure.update_layout(
        title="۱۰ محصول برتر از نظر درآمد",
        xaxis_title="درآمد (USD)",
        yaxis_title="محصول",
        margin={"l": 160, "r": 30, "t": 60, "b": 40},
        template="plotly_dark",
    )
    return figure
