"""Operations and supply chain dashboard page with shared filters."""

from __future__ import annotations

import dash
import pandas as pd
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

from dash_app.dependencies import data_gateway
from dash_app.utils import build_empty_figure, coerce_optional_int, format_number


dash.register_page(__name__, path="/operations", name="عملیات")


def layout() -> html.Div:
    return dbc.Container(
        fluid=True,
        className="px-0",
        children=[dcc.Loading(html.Div(id="operations-content"), type="circle")],
    )


@dash.callback(Output("operations-content", "children"), Input("filters-store", "data"))
def _render_operations(filters: dict[str, int | None] | None) -> list[html.Component]:
    filters = filters or {}
    year = coerce_optional_int(filters.get("year"))
    month = coerce_optional_int(filters.get("month"))

    dataset = data_gateway.get_operations_dataset(year=year, month=month)
    inventory = dataset["inventory"].copy()
    safety_alerts = dataset["safety_alerts"].copy()
    purchase_orders = dataset["purchase_orders"].copy()

    inventory_fig, safety_fig = _build_inventory_figures(inventory)
    purchase_orders_fig = _build_purchase_orders_figure(purchase_orders)
    safety_alerts_table = _build_safety_alerts_table(safety_alerts)

    return [
        dbc.Row(
            [
                dbc.Col(dcc.Graph(figure=inventory_fig), lg=6, xs=12),
                dbc.Col(dcc.Graph(figure=safety_fig), lg=6, xs=12),
            ],
            className="gy-4",
        ),
        dbc.Row(dbc.Col(dcc.Graph(figure=purchase_orders_fig), lg=12), className="gy-4"),
        dbc.Row(
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader("هشدار موجودی زیر سطح ایمنی"),
                        dbc.CardBody(safety_alerts_table),
                    ],
                    className="shadow-sm",
                )
            ),
            className="gy-4",
        ),
    ]


def _build_inventory_figures(
    inventory: pd.DataFrame,
) -> tuple[go.Figure, go.Figure]:
    if inventory.empty:
        empty_inventory = build_empty_figure("موجودی کالای انبار", "تعداد موجودی")
        empty_safety = build_empty_figure("اقلام زیر سطح ایمنی", "تعداد اقلام")
        return empty_inventory, empty_safety

    inventory_fig = px.bar(
        inventory,
        x="Location",
        y="QuantityOnHand",
        color="Category",
        barmode="stack",
        title="موجودی کالای انبار بر اساس موقعیت و دسته",
    )
    inventory_fig.update_layout(
        xaxis_title="انبار",
        yaxis_title="تعداد موجودی",
        legend_title="دسته‌بندی محصول",
        template="plotly_dark",
        margin={"l": 40, "r": 40, "t": 60, "b": 80},
    )

    safety_fig = px.bar(
        inventory,
        x="Location",
        y="BelowSafetyCount",
        color="Category",
        title="تعداد اقلام زیر سطح ایمنی",
    )
    safety_fig.update_layout(
        xaxis_title="انبار",
        yaxis_title="تعداد اقلام",
        legend_title="دسته‌بندی محصول",
        template="plotly_dark",
        margin={"l": 40, "r": 40, "t": 60, "b": 80},
    )

    return inventory_fig, safety_fig


def _build_purchase_orders_figure(purchase_orders: pd.DataFrame) -> go.Figure:
    if purchase_orders.empty:
        return build_empty_figure("کارایی تامین‌کنندگان", "ارزش سفارش (USD)")

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=purchase_orders["VendorName"],
            y=purchase_orders["TotalSpend"],
            name="ارزش سفارش",
            marker_color="#f39c12",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=purchase_orders["VendorName"],
            y=purchase_orders["AvgLeadTimeDays"],
            name="میانگین زمان تأمین (روز)",
            yaxis="y2",
            mode="lines+markers",
            marker_color="#27ae60",
        )
    )
    figure.update_layout(
        title="کارایی تامین‌کنندگان",
        xaxis_title="تامین‌کننده",
        yaxis_title="ارزش سفارش (USD)",
        yaxis2={
            "title": "میانگین زمان تأمین (روز)",
            "overlaying": "y",
            "side": "right",
            "showgrid": False,
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": -0.25,
            "xanchor": "center",
            "x": 0.5,
        },
        template="plotly_dark",
        margin={"l": 40, "r": 60, "t": 60, "b": 120},
    )
    return figure


def _build_safety_alerts_table(safety_alerts: pd.DataFrame) -> html.Component:
    if safety_alerts.empty:
        return html.P("هیچ محصولی زیر سطح ایمنی نیست.")

    header = html.Thead(
        html.Tr(
            [
                html.Th("شناسه محصول"),
                html.Th("نام محصول"),
                html.Th("دسته"),
                html.Th("محل (قفسه/جایگاه)"),
                html.Th("موجودی"),
                html.Th("Safety Stock"),
                html.Th("نقطه سفارش"),
            ]
        )
    )

    rows = []
    for _, row in safety_alerts.iterrows():
        rows.append(
            html.Tr(
                [
                    html.Td(row["ProductID"]),
                    html.Td(row["ProductName"]),
                    html.Td(row["Category"]),
                    html.Td(f"{row['Shelf']} / {row['Bin']}"),
                    html.Td(format_number(int(row["Quantity"]))),
                    html.Td(format_number(int(row["SafetyStockLevel"]))),
                    html.Td(format_number(int(row["ReorderPoint"]))),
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
