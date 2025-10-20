"""Data access layer responsible for querying SQL Server and preparing analytics."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .cache import TTLCache
from .config import load_sql_config
from . import queries


def _filter_by_period(
    frame: pd.DataFrame, column: str, year: int | None, month: int | None
) -> pd.DataFrame:
    """Return a filtered copy of *frame* limited to the requested year and month."""
    if frame.empty:
        return frame.copy()

    mask = pd.Series(True, index=frame.index)
    if year is not None:
        mask &= frame[column].dt.year == year
    if month is not None:
        mask &= frame[column].dt.month == month

    return frame.loc[mask].copy()


def _last_n_months(frame: pd.DataFrame, column: str, months: int) -> pd.DataFrame:
    """Slice the dataframe to the most recent *months* months (including latest available)."""
    if frame.empty:
        return frame.copy()

    latest = pd.to_datetime(frame[column].max())
    if pd.isna(latest):
        return frame.copy()

    latest_month_start = latest.replace(day=1)
    cutoff = latest_month_start - pd.DateOffset(months=months - 1)
    return frame.loc[frame[column] >= cutoff].copy()


class DataGateway:
    """Centralized access point for analytical datasets with lightweight caching."""

    def __init__(self, cache_ttl_seconds: int = 900) -> None:
        config = load_sql_config()
        self._engine: Engine = create_engine(
            config.sqlalchemy_url(),
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        self._cache = TTLCache(ttl_seconds=cache_ttl_seconds)

    def _read_dataframe(self, cache_key: str, sql: str) -> pd.DataFrame:
        def loader() -> pd.DataFrame:
            with self._engine.connect() as connection:
                frame = pd.read_sql_query(text(sql), connection)
            return frame

        # Return a copy to protect cached frames from accidental mutation.
        return self._cache.get(cache_key, loader).copy()

    # ------------------------------------------------------------------ overview
    def get_overview_dataset(
        self, year: int | None = None, month: int | None = None
    ) -> dict[str, pd.DataFrame | dict[str, float | None]]:
        """Fetch monthly order totals, KPIs, and supporting tables."""
        monthly = self._read_dataframe("overview:monthly", queries.OVERVIEW_METRICS)
        monthly["OrderMonth"] = pd.to_datetime(monthly["OrderMonth"])
        monthly.sort_values("OrderMonth", inplace=True)

        if year is None and month is None:
            monthly_for_view = monthly.copy()
        else:
            monthly_for_view = _filter_by_period(monthly, "OrderMonth", year, month)

        kpis = self._compute_overview_kpis(monthly, year, month)

        territory = self._read_dataframe("overview:territory", queries.TERRITORY_REVENUE)
        territory["OrderMonth"] = pd.to_datetime(territory["OrderMonth"])
        territory.sort_values("OrderMonth", inplace=True)
        if year is None and month is None:
            territory_scope = _last_n_months(territory, "OrderMonth", 12)
        else:
            territory_scope = _filter_by_period(territory, "OrderMonth", year, month)
        if territory_scope.empty:
            territory_summary = territory_scope.loc[:, ["Territory", "Revenue"]].head(0)
        else:
            territory_summary = (
                territory_scope.groupby("Territory", as_index=False)["Revenue"].sum()
                .sort_values("Revenue", ascending=False)
            )

        products = self._read_dataframe("overview:products", queries.TOP_PRODUCTS)
        products["OrderMonth"] = pd.to_datetime(products["OrderMonth"])
        products.sort_values("OrderMonth", inplace=True)
        if year is None and month is None:
            products_scope = _last_n_months(products, "OrderMonth", 12)
        else:
            products_scope = _filter_by_period(products, "OrderMonth", year, month)
        if products_scope.empty:
            top_products = products_scope.loc[:, ["ProductName", "Revenue", "Quantity"]].head(0)
        else:
            top_products = (
                products_scope.groupby(["ProductID", "ProductName"], as_index=False)
                .agg({"Revenue": "sum", "Quantity": "sum"})
                .sort_values("Revenue", ascending=False)
                .head(10)
            )
            top_products = top_products[["ProductName", "Revenue", "Quantity"]]

        return {
            "monthly": monthly_for_view,
            "territory": territory_summary,
            "top_products": top_products,
            "kpis": kpis,
        }

    def _compute_overview_kpis(
        self, monthly: pd.DataFrame, year: int | None, month: int | None
    ) -> dict[str, float | None]:
        today = pd.Timestamp.today()

        if year is None:
            current_year = today.year
            if month is None:
                current_month_limit = today.month
                previous_month_limit = today.month
            else:
                current_month_limit = month
                previous_month_limit = month
        else:
            current_year = year
            current_month_limit = 12 if month is None else month
            previous_month_limit = 12 if month is None else month

        def _mask(target_year: int, month_limit: int, exact_month: int | None) -> pd.Series:
            mask = monthly["OrderMonth"].dt.year == target_year
            if exact_month is not None:
                mask &= monthly["OrderMonth"].dt.month == exact_month
            else:
                mask &= monthly["OrderMonth"].dt.month <= month_limit
            return mask

        current_mask = _mask(current_year, current_month_limit, month)
        previous_year = current_year - 1
        previous_mask = _mask(previous_year, previous_month_limit, month)

        current_revenue = float(monthly.loc[current_mask, "Revenue"].sum())
        previous_revenue = float(monthly.loc[previous_mask, "Revenue"].sum())
        current_orders = int(monthly.loc[current_mask, "Orders"].sum())
        previous_orders = int(monthly.loc[previous_mask, "Orders"].sum())
        current_side_costs = float(
            (monthly.loc[current_mask, "Revenue"] - monthly.loc[current_mask, "Subtotal"]).sum()
        )
        current_freight = float(monthly.loc[current_mask, "Freight"].sum())

        revenue_growth = (
            (current_revenue - previous_revenue) / previous_revenue
            if previous_revenue > 0
            else None
        )
        order_growth = (
            (current_orders - previous_orders) / previous_orders if previous_orders > 0 else None
        )
        average_order_value = (
            current_revenue / current_orders if current_orders > 0 else None
        )

        return {
            "revenue_ytd": current_revenue,
            "revenue_growth": revenue_growth,
            "orders_ytd": current_orders,
            "order_growth": order_growth,
            "average_order_value": average_order_value,
            "side_costs_ytd": current_side_costs,
            "freight_ytd": current_freight,
        }

    # -------------------------------------------------------------------- sales
    def get_sales_dataset(
        self, year: int | None = None, month: int | None = None
    ) -> dict[str, pd.DataFrame]:
        """Retrieve sales category trends and salesperson performance."""
        category = self._read_dataframe("sales:category", queries.SALES_BY_CATEGORY)
        category["OrderMonth"] = pd.to_datetime(category["OrderMonth"])
        category.sort_values("OrderMonth", inplace=True)
        if year is not None or month is not None:
            category_scope = _filter_by_period(category, "OrderMonth", year, month)
        else:
            category_scope = category.copy()

        salesperson = self._read_dataframe("sales:salespersons", queries.SALESPERSON_PERFORMANCE)
        salesperson["OrderMonth"] = pd.to_datetime(salesperson["OrderMonth"])
        salesperson.sort_values("OrderMonth", inplace=True)
        if year is None and month is None:
            salesperson_scope = _last_n_months(salesperson, "OrderMonth", 12)
        else:
            salesperson_scope = _filter_by_period(salesperson, "OrderMonth", year, month)

        if salesperson_scope.empty:
            salesperson_summary = salesperson_scope.loc[
                :, ["SalesPerson", "Revenue", "Orders", "Subtotal", "Freight"]
            ].head(0)
        else:
            salesperson_summary = (
                salesperson_scope.groupby("SalesPerson", as_index=False)
                .agg(
                    {
                        "Revenue": "sum",
                        "Subtotal": "sum",
                        "Freight": "sum",
                        "Orders": "sum",
                    }
                )
                .sort_values("Revenue", ascending=False)
            )

        return {
            "category": category_scope,
            "salesperson": salesperson_summary,
        }

    # ----------------------------------------------------------------- customers
    def get_customer_dataset(
        self, year: int | None = None, month: int | None = None
    ) -> dict[str, pd.DataFrame]:
        """Load customer acquisition cohorts and top-customer leaderboard."""
        cohorts = self._read_dataframe("customers:cohorts", queries.CUSTOMER_COHORTS)
        cohorts["OrderMonth"] = pd.to_datetime(cohorts["OrderMonth"])
        cohorts.sort_values("OrderMonth", inplace=True)
        if year is not None or month is not None:
            cohorts_scope = _filter_by_period(cohorts, "OrderMonth", year, month)
        else:
            cohorts_scope = cohorts.copy()

        top_customers = self._read_dataframe("customers:top", queries.TOP_CUSTOMERS)
        top_customers["OrderMonth"] = pd.to_datetime(top_customers["OrderMonth"])
        top_customers["LastOrderDate"] = pd.to_datetime(top_customers["LastOrderDate"])
        top_customers.sort_values("OrderMonth", inplace=True)
        if year is None and month is None:
            top_scope = _last_n_months(top_customers, "OrderMonth", 24)
        else:
            top_scope = _filter_by_period(top_customers, "OrderMonth", year, month)

        if top_scope.empty:
            top_summary = top_scope.loc[
                :, ["CustomerID", "CustomerName", "Revenue", "Orders", "LastOrderDate"]
            ].head(0)
        else:
            top_summary = (
                top_scope.groupby(["CustomerID", "CustomerName"], as_index=False)
                .agg({"Revenue": "sum", "Orders": "sum", "LastOrderDate": "max"})
                .sort_values("Revenue", ascending=False)
                .head(15)
            )

        return {
            "cohorts": cohorts_scope,
            "top_customers": top_summary,
        }

    # -------------------------------------------------------------- operations
    def get_operations_dataset(
        self, year: int | None = None, month: int | None = None
    ) -> dict[str, pd.DataFrame]:
        """Gather inventory, safety, and procurement performance data."""
        inventory = self._read_dataframe("operations:inventory", queries.INVENTORY_STATUS)
        safety_alerts = self._read_dataframe("operations:safety", queries.SAFETY_STOCK_ALERTS)
        purchase_orders = self._read_dataframe(
            "operations:lead_time", queries.PURCHASE_ORDER_LEAD_TIME
        )
        purchase_orders["OrderMonth"] = pd.to_datetime(purchase_orders["OrderMonth"])
        purchase_orders.sort_values("OrderMonth", inplace=True)

        if year is None and month is None:
            purchase_scope = _last_n_months(purchase_orders, "OrderMonth", 24)
        else:
            purchase_scope = _filter_by_period(purchase_orders, "OrderMonth", year, month)

        if purchase_scope.empty:
            purchase_summary = purchase_scope.loc[
                :, ["VendorName", "AvgLeadTimeDays", "OrdersCount", "TotalSpend"]
            ].head(0)
        else:
            def _aggregate_vendor(group: pd.DataFrame) -> pd.Series:
                total_orders = group["OrdersCount"].sum()
                weighted_lead = (
                    (group["AvgLeadTimeDays"] * group["OrdersCount"]).sum() / total_orders
                    if total_orders
                    else None
                )
                return pd.Series(
                    {
                        "AvgLeadTimeDays": weighted_lead,
                        "OrdersCount": total_orders,
                        "TotalSpend": group["TotalSpend"].sum(),
                    }
                )

            purchase_summary = (
                purchase_scope.groupby("VendorName", as_index=False)
                .apply(_aggregate_vendor)
                .reset_index(drop=True)
                .sort_values(["AvgLeadTimeDays", "TotalSpend"], ascending=[True, False])
            )

        return {
            "inventory": inventory,
            "safety_alerts": safety_alerts,
            "purchase_orders": purchase_summary,
        }

    def clear_cache(self) -> None:
        """Expose manual cache invalidation (optional admin feature)."""
        self._cache.clear()
