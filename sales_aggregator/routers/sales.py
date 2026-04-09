from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from sales_aggregator.models.analytics import SalesCreatedResponse, SalesListResponse
from sales_aggregator.models.sale import Marketplace, SaleIn, SaleStatus
from sales_aggregator.services.storage import InMemorySaleStorage, get_storage

router = APIRouter(tags=["sales"])


@router.post(
    "/sales",
    response_model=SalesCreatedResponse,
    status_code=201,
    summary="Create sales batch",
)
async def create_sales(
    sales: list[SaleIn],
    storage: InMemorySaleStorage = Depends(get_storage),
) -> SalesCreatedResponse:
    added = storage.add_many(sales)
    return SalesCreatedResponse(added=added)


@router.get("/sales", response_model=SalesListResponse, summary="List sales with filters")
async def list_sales(
    marketplace: Marketplace | None = Query(default=None),
    status: SaleStatus | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    storage: InMemorySaleStorage = Depends(get_storage),
) -> SalesListResponse:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be less or equal to date_to")

    items, total = storage.list_filtered(
        marketplace=marketplace,
        status=status,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return SalesListResponse(total=total, page=page, page_size=page_size, items=items)

