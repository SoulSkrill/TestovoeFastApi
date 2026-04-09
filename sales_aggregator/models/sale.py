from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Marketplace(str, Enum):
    OZON = "ozon"
    WILDBERRIES = "wildberries"
    YANDEX_MARKET = "yandex_market"


class SaleStatus(str, Enum):
    DELIVERED = "delivered"
    RETURNED = "returned"
    CANCELLED = "cancelled"


class SaleIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "order_id": "ORD-001",
                "marketplace": "ozon",
                "product_name": "USB-C Cable",
                "quantity": 3,
                "price": 450.0,
                "cost_price": 120.0,
                "status": "delivered",
                "sold_at": "2025-03-15",
            }
        }
    )

    order_id: str = Field(min_length=1, max_length=64)
    marketplace: Marketplace
    product_name: str = Field(min_length=1, max_length=255)
    quantity: int = Field(ge=1)
    price: float = Field(gt=0)
    cost_price: float = Field(gt=0)
    status: SaleStatus
    sold_at: date

    @field_validator("sold_at")
    @classmethod
    def validate_sold_at(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("sold_at cannot be in the future")
        return value


class SaleOut(SaleIn):
    pass
