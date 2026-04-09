from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from threading import RLock

from sales_aggregator.models.sale import Marketplace, SaleIn, SaleOut, SaleStatus


class InMemorySaleStorage:
    def __init__(self) -> None:
        self._sales: list[SaleOut] = []
        self._lock = RLock()

    def add_many(self, sales: Sequence[SaleIn | SaleOut]) -> int:
        with self._lock:
            for sale in sales:
                self._sales.append(SaleOut.model_validate(sale.model_dump()))
        return len(sales)

    def get_filtered(
        self,
        *,
        marketplace: Marketplace | None = None,
        status: SaleStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[SaleOut]:
        with self._lock:
            snapshot = list(self._sales)
        return self._apply_filters(
            snapshot,
            marketplace=marketplace,
            status=status,
            date_from=date_from,
            date_to=date_to,
        )

    def list_filtered(
        self,
        *,
        marketplace: Marketplace | None = None,
        status: SaleStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SaleOut], int]:
        filtered = self.get_filtered(
            marketplace=marketplace,
            status=status,
            date_from=date_from,
            date_to=date_to,
        )
        total = len(filtered)
        start = (page - 1) * page_size
        end = start + page_size
        return filtered[start:end], total

    def clear(self) -> None:
        with self._lock:
            self._sales.clear()

    @staticmethod
    def _apply_filters(
        sales: list[SaleOut],
        *,
        marketplace: Marketplace | None = None,
        status: SaleStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[SaleOut]:
        result = sales
        if marketplace is not None:
            result = [sale for sale in result if sale.marketplace == marketplace]
        if status is not None:
            result = [sale for sale in result if sale.status == status]
        if date_from is not None:
            result = [sale for sale in result if sale.sold_at >= date_from]
        if date_to is not None:
            result = [sale for sale in result if sale.sold_at <= date_to]
        return result


_storage = InMemorySaleStorage()


def get_storage() -> InMemorySaleStorage:
    return _storage

