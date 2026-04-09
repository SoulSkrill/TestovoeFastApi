from __future__ import annotations

from datetime import date
from io import BytesIO

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import ValidationError

from sales_aggregator.models.analytics import (
    CsvUploadError,
    CsvUploadResponse,
    GroupBy,
    SummaryItem,
    SummaryMetrics,
    SummaryResponse,
    SummaryUsdResponse,
    TopProductItem,
    TopProductsResponse,
    TopProductsSortBy,
)
from sales_aggregator.models.sale import Marketplace, SaleIn
from sales_aggregator.services.aggregation import (
    build_summary_rows,
    build_top_products,
    filter_dataframe,
    sales_to_dataframe,
)
from sales_aggregator.services.currency import CurrencyService, CurrencyServiceError, get_currency_service
from sales_aggregator.services.storage import InMemorySaleStorage, get_storage

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=SummaryResponse, summary="Summary metrics")
async def analytics_summary(
    date_from: date = Query(...),
    date_to: date = Query(...),
    marketplace: Marketplace | None = Query(default=None),
    group_by: GroupBy | None = Query(default=None),
    storage: InMemorySaleStorage = Depends(get_storage),
) -> SummaryResponse:
    _validate_date_range(date_from, date_to)

    summary_response = _build_summary_response(
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
        storage=storage,
    )
    return summary_response


@router.get("/summary-usd", response_model=SummaryUsdResponse, summary="Summary metrics in USD")
async def analytics_summary_usd(
    date_from: date = Query(...),
    date_to: date = Query(...),
    marketplace: Marketplace | None = Query(default=None),
    group_by: GroupBy | None = Query(default=None),
    storage: InMemorySaleStorage = Depends(get_storage),
    currency_service: CurrencyService = Depends(get_currency_service),
) -> SummaryUsdResponse:
    _validate_date_range(date_from, date_to)

    base_response = _build_summary_response(
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
        storage=storage,
    )

    try:
        usd_rate = await currency_service.get_usd_rate()
    except CurrencyServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    usd_items: list[SummaryItem] = []
    for item in base_response.items:
        metrics = item.metrics
        usd_metrics = SummaryMetrics(
            total_revenue=round(metrics.total_revenue / usd_rate, 2),
            total_cost=round(metrics.total_cost / usd_rate, 2),
            gross_profit=round(metrics.gross_profit / usd_rate, 2),
            margin_percent=metrics.margin_percent,
            total_orders=metrics.total_orders,
            avg_order_value=round(metrics.avg_order_value / usd_rate, 2),
            return_rate=metrics.return_rate,
        )
        usd_items.append(SummaryItem(group=item.group, metrics=usd_metrics))

    return SummaryUsdResponse(
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
        items=usd_items,
        usd_rate=usd_rate,
    )


@router.get("/top-products", response_model=TopProductsResponse, summary="Top products")
async def top_products(
    date_from: date = Query(...),
    date_to: date = Query(...),
    sort_by: TopProductsSortBy = Query(default=TopProductsSortBy.REVENUE),
    limit: int = Query(default=10, ge=1, le=200),
    storage: InMemorySaleStorage = Depends(get_storage),
) -> TopProductsResponse:
    _validate_date_range(date_from, date_to)

    sales = storage.get_filtered(date_from=date_from, date_to=date_to)
    frame = sales_to_dataframe(sales)
    filtered = filter_dataframe(frame, date_from=date_from, date_to=date_to)

    items = [TopProductItem(**row) for row in build_top_products(filtered, sort_by=sort_by, limit=limit)]
    return TopProductsResponse(
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        limit=limit,
        items=items,
    )


@router.post("/upload-csv", response_model=CsvUploadResponse, summary="Upload sales from CSV")
async def upload_csv(
    file: UploadFile = File(...),
    storage: InMemorySaleStorage = Depends(get_storage),
) -> CsvUploadResponse:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="CSV file is empty")

    try:
        frame = pd.read_csv(BytesIO(content))
    except Exception as exc:  # pragma: no cover - error kind depends on parser
        raise HTTPException(status_code=400, detail=f"Unable to parse CSV: {exc}") from exc

    required_columns = {
        "order_id",
        "marketplace",
        "product_name",
        "quantity",
        "price",
        "cost_price",
        "status",
        "sold_at",
    }
    missing_columns = sorted(required_columns - set(frame.columns))
    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {', '.join(missing_columns)}",
        )

    valid_sales: list[SaleIn] = []
    errors: list[CsvUploadError] = []

    for row_number, record in enumerate(frame.to_dict(orient="records"), start=2):
        normalized_record = {
            key: (None if pd.isna(value) else value)
            for key, value in record.items()
        }
        try:
            sale = SaleIn.model_validate(normalized_record)
            valid_sales.append(sale)
        except ValidationError as exc:
            errors.append(
                CsvUploadError(
                    row=row_number,
                    message=_format_validation_error(exc),
                )
            )

    if valid_sales:
        storage.add_many(valid_sales)

    return CsvUploadResponse(
        loaded_count=len(valid_sales),
        error_count=len(errors),
        errors=errors,
    )


def _build_summary_response(
    *,
    date_from: date,
    date_to: date,
    marketplace: Marketplace | None,
    group_by: GroupBy | None,
    storage: InMemorySaleStorage,
) -> SummaryResponse:
    sales = storage.get_filtered(date_from=date_from, date_to=date_to, marketplace=marketplace)
    frame = sales_to_dataframe(sales)
    filtered = filter_dataframe(
        frame,
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
    )
    rows = build_summary_rows(filtered, group_by=group_by)
    items = [
        SummaryItem(group=row["group"], metrics=SummaryMetrics(**row["metrics"]))
        for row in rows
    ]
    return SummaryResponse(
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
        items=items,
    )


def _format_validation_error(error: ValidationError) -> str:
    chunks = []
    for item in error.errors():
        loc = ".".join(str(part) for part in item.get("loc", []))
        msg = item.get("msg", "validation error")
        chunks.append(f"{loc}: {msg}")
    return "; ".join(chunks)


def _validate_date_range(date_from: date, date_to: date) -> None:
    if date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be less or equal to date_to")

