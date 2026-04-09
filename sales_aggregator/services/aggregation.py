from __future__ import annotations

from datetime import date

import pandas as pd

from sales_aggregator.models.analytics import GroupBy, TopProductsSortBy
from sales_aggregator.models.sale import Marketplace, SaleOut, SaleStatus


def sales_to_dataframe(sales: list[SaleOut]) -> pd.DataFrame:
    columns = [
        "order_id",
        "marketplace",
        "product_name",
        "quantity",
        "price",
        "cost_price",
        "status",
        "sold_at",
        "revenue",
        "cost",
        "profit",
    ]
    if not sales:
        return pd.DataFrame(columns=columns)

    records = [
        {
            "order_id": sale.order_id,
            "marketplace": sale.marketplace.value,
            "product_name": sale.product_name,
            "quantity": sale.quantity,
            "price": sale.price,
            "cost_price": sale.cost_price,
            "status": sale.status.value,
            "sold_at": sale.sold_at,
        }
        for sale in sales
    ]
    frame = pd.DataFrame.from_records(records)
    frame["revenue"] = frame["price"] * frame["quantity"]
    frame["cost"] = frame["cost_price"] * frame["quantity"]
    frame["profit"] = frame["revenue"] - frame["cost"]
    return frame


def filter_dataframe(
    frame: pd.DataFrame,
    *,
    date_from: date,
    date_to: date,
    marketplace: Marketplace | None = None,
) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    mask = (frame["sold_at"] >= date_from) & (frame["sold_at"] <= date_to)
    if marketplace is not None:
        mask &= frame["marketplace"] == marketplace.value
    return frame.loc[mask].copy()


def build_summary_rows(frame: pd.DataFrame, group_by: GroupBy | None) -> list[dict]:
    if frame.empty and group_by is None:
        return [{"group": "all", "metrics": _build_metrics(frame)}]
    if frame.empty:
        return []

    if group_by is None:
        return [{"group": "all", "metrics": _build_metrics(frame)}]

    group_column = group_by.value
    if group_by == GroupBy.DATE:
        group_column = "sold_at"

    rows: list[dict] = []
    sorted_frame = frame.sort_values(by=[group_column])
    grouped = sorted_frame.groupby(group_column, dropna=False)
    for key, group in grouped:
        label = key.isoformat() if hasattr(key, "isoformat") else str(key)
        rows.append({"group": label, "metrics": _build_metrics(group)})
    return rows


def build_top_products(
    frame: pd.DataFrame,
    *,
    sort_by: TopProductsSortBy,
    limit: int,
) -> list[dict]:
    if frame.empty:
        return []

    delivered = frame[frame["status"] == SaleStatus.DELIVERED.value]
    if delivered.empty:
        return []

    aggregated = (
        delivered.groupby("product_name", as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            quantity=("quantity", "sum"),
            profit=("profit", "sum"),
        )
        .sort_values(by=[sort_by.value, "product_name"], ascending=[False, True])
        .head(limit)
    )
    return [
        {
            "product_name": row["product_name"],
            "revenue": _round2(row["revenue"]),
            "quantity": int(row["quantity"]),
            "profit": _round2(row["profit"]),
        }
        for _, row in aggregated.iterrows()
    ]


def _build_metrics(frame: pd.DataFrame) -> dict:
    delivered = frame[frame["status"] == SaleStatus.DELIVERED.value]
    revenue = float(delivered["revenue"].sum()) if not delivered.empty else 0.0
    cost = float(delivered["cost"].sum()) if not delivered.empty else 0.0
    gross_profit = revenue - cost
    total_orders = int(frame["order_id"].nunique()) if not frame.empty else 0

    returned_count = int((frame["status"] == SaleStatus.RETURNED.value).sum())
    delivered_count = int((frame["status"] == SaleStatus.DELIVERED.value).sum())
    denominator = delivered_count + returned_count

    margin_percent = _safe_div(gross_profit, revenue) * 100
    avg_order_value = _safe_div(revenue, total_orders)
    return_rate = _safe_div(returned_count, denominator) * 100

    return {
        "total_revenue": _round2(revenue),
        "total_cost": _round2(cost),
        "gross_profit": _round2(gross_profit),
        "margin_percent": _round2(margin_percent),
        "total_orders": total_orders,
        "avg_order_value": _round2(avg_order_value),
        "return_rate": _round2(return_rate),
    }


def _safe_div(numerator: float, denominator: float) -> float:
    if denominator == 0:
        return 0.0
    return float(numerator) / float(denominator)


def _round2(value: float) -> float:
    return round(float(value), 2)

