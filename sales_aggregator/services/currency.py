from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import httpx


class CurrencyServiceError(RuntimeError):
    pass


class CurrencyService:
    CBR_DAILY_URL = "https://www.cbr-xml-daily.ru/daily_json.js"
    CACHE_TTL = timedelta(hours=1)

    def __init__(self) -> None:
        self._usd_rate: float | None = None
        self._updated_at: datetime | None = None
        self._lock = asyncio.Lock()

    async def get_usd_rate(self) -> float:
        async with self._lock:
            if self._is_cache_valid():
                return self._usd_rate or 0.0

            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(self.CBR_DAILY_URL)
                    response.raise_for_status()
                    payload = response.json()
            except httpx.HTTPError as exc:
                raise CurrencyServiceError("Currency provider is unavailable") from exc

            try:
                rate = float(payload["Valute"]["USD"]["Value"])
            except (KeyError, TypeError, ValueError) as exc:
                raise CurrencyServiceError("Currency provider returned invalid payload") from exc

            if rate <= 0:
                raise CurrencyServiceError("Currency provider returned non-positive USD rate")

            self._usd_rate = rate
            self._updated_at = datetime.now(timezone.utc)
            return rate

    def clear_cache(self) -> None:
        self._usd_rate = None
        self._updated_at = None

    def _is_cache_valid(self) -> bool:
        if self._usd_rate is None or self._updated_at is None:
            return False
        age = datetime.now(timezone.utc) - self._updated_at
        return age <= self.CACHE_TTL


_currency_service = CurrencyService()


def get_currency_service() -> CurrencyService:
    return _currency_service

