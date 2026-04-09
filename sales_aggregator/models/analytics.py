from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field

from sales_aggregator.models.sale import Marketplace, SaleOut


class GroupBy(str, Enum):
    MARKETPLACE = "marketplace"
    DATE = "date"
    STATUS = "status"


class TopProductsSortBy(str, Enum):
    REVENUE = "revenue"
    QUANTITY = "quantity"
    PROFIT = "profit"


class SalesCreatedResponse(BaseModel):
    added: int


class SalesListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[SaleOut]


class SummaryMetrics(BaseModel):
    total_revenue: float
    total_cost: float
    gross_profit: float
    margin_percent: float
    total_orders: int
    avg_order_value: float
    return_rate: float


class SummaryItem(BaseModel):
    group: str
    metrics: SummaryMetrics


class SummaryResponse(BaseModel):
    date_from: date
    date_to: date
    marketplace: Marketplace | None = None
    group_by: GroupBy | None = None
    items: list[SummaryItem]


class SummaryUsdResponse(SummaryResponse):
    usd_rate: float = Field(gt=0)


class TopProductItem(BaseModel):
    product_name: str
    revenue: float
    quantity: int
    profit: float


class TopProductsResponse(BaseModel):
    date_from: date
    date_to: date
    sort_by: TopProductsSortBy
    limit: int
    items: list[TopProductItem]


class CsvUploadError(BaseModel):
    row: int
    message: str


class CsvUploadResponse(BaseModel):
    loaded_count: int
    error_count: int
    errors: list[CsvUploadError]

