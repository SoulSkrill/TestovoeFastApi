from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from sales_aggregator.main import app
from sales_aggregator.services.currency import get_currency_service
from sales_aggregator.services.storage import get_storage


@pytest.fixture(autouse=True)
def clear_state() -> None:
    get_storage().clear()
    get_currency_service().clear_cache()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)

