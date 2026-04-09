from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import FastAPI

from sales_aggregator.routers.analytics import router as analytics_router
from sales_aggregator.routers.sales import router as sales_router


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        return json.dumps(payload, ensure_ascii=True)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(logging.INFO)


configure_logging()

app = FastAPI(
    title="Sales Aggregator API",
    version="1.0.0",
    description="REST API for loading, storing and aggregating marketplace sales data.",
    openapi_tags=[
        {"name": "sales", "description": "Sales CRUD and filtering operations"},
        {"name": "analytics", "description": "Analytical reports and CSV upload"},
    ],
)
app.include_router(sales_router)
app.include_router(analytics_router)


@app.get("/health", tags=["service"], summary="Health check")
async def health() -> dict[str, str]:
    return {"status": "ok"}

