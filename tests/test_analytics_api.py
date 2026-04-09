from __future__ import annotations

import pytest

from sales_aggregator.services.currency import get_currency_service


@pytest.fixture()
def prepared_data(client) -> None:
    payload = [
        {
            "order_id": "ORD-1",
            "marketplace": "ozon",
            "product_name": "USB-C Cable",
            "quantity": 2,
            "price": 100.0,
            "cost_price": 60.0,
            "status": "delivered",
            "sold_at": "2025-03-10",
        },
        {
            "order_id": "ORD-2",
            "marketplace": "ozon",
            "product_name": "USB-C Cable",
            "quantity": 1,
            "price": 100.0,
            "cost_price": 60.0,
            "status": "returned",
            "sold_at": "2025-03-11",
        },
        {
            "order_id": "ORD-3",
            "marketplace": "wildberries",
            "product_name": "Mouse",
            "quantity": 1,
            "price": 500.0,
            "cost_price": 300.0,
            "status": "delivered",
            "sold_at": "2025-03-11",
        },
        {
            "order_id": "ORD-4",
            "marketplace": "ozon",
            "product_name": "Keyboard",
            "quantity": 1,
            "price": 700.0,
            "cost_price": 400.0,
            "status": "cancelled",
            "sold_at": "2025-03-12",
        },
    ]
    response = client.post("/sales", json=payload)
    assert response.status_code == 201


def test_summary_grouped_by_marketplace(client, prepared_data) -> None:
    response = client.get(
        "/analytics/summary",
        params={"date_from": "2025-03-10", "date_to": "2025-03-12", "group_by": "marketplace"},
    )
    assert response.status_code == 200
    items = {item["group"]: item["metrics"] for item in response.json()["items"]}

    ozon = items["ozon"]
    assert ozon["total_revenue"] == pytest.approx(200.0)
    assert ozon["total_cost"] == pytest.approx(120.0)
    assert ozon["gross_profit"] == pytest.approx(80.0)
    assert ozon["margin_percent"] == pytest.approx(40.0)
    assert ozon["total_orders"] == 3
    assert ozon["avg_order_value"] == pytest.approx(66.67)
    assert ozon["return_rate"] == pytest.approx(50.0)

    wildberries = items["wildberries"]
    assert wildberries["total_revenue"] == pytest.approx(500.0)
    assert wildberries["gross_profit"] == pytest.approx(200.0)
    assert wildberries["total_orders"] == 1
    assert wildberries["return_rate"] == pytest.approx(0.0)


def test_top_products(client, prepared_data) -> None:
    response = client.get(
        "/analytics/top-products",
        params={
            "date_from": "2025-03-10",
            "date_to": "2025-03-12",
            "sort_by": "profit",
            "limit": 2,
        },
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 2
    assert items[0]["product_name"] == "Mouse"
    assert items[0]["profit"] == pytest.approx(200.0)
    assert items[1]["product_name"] == "USB-C Cable"
    assert items[1]["profit"] == pytest.approx(80.0)


def test_summary_usd(client, prepared_data, monkeypatch) -> None:
    async def fake_rate() -> float:
        return 100.0

    monkeypatch.setattr(get_currency_service(), "get_usd_rate", fake_rate)

    response = client.get(
        "/analytics/summary-usd",
        params={"date_from": "2025-03-10", "date_to": "2025-03-12"},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["usd_rate"] == pytest.approx(100.0)
    metrics = body["items"][0]["metrics"]
    assert metrics["total_revenue"] == pytest.approx(7.0)
    assert metrics["total_cost"] == pytest.approx(4.2)
    assert metrics["gross_profit"] == pytest.approx(2.8)
    assert metrics["avg_order_value"] == pytest.approx(1.75)


def test_upload_csv(client) -> None:
    csv_payload = """order_id,marketplace,product_name,quantity,price,cost_price,status,sold_at
ORD-10,ozon,Cable,1,100,60,delivered,2025-03-10
ORD-11,ozon,Cable,0,100,60,delivered,2025-03-10
ORD-12,wildberries,Mouse,2,500,300,returned,2025-03-11
"""
    response = client.post(
        "/analytics/upload-csv",
        files={"file": ("sales.csv", csv_payload, "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["loaded_count"] == 2
    assert body["error_count"] == 1
    assert body["errors"][0]["row"] == 3

    list_response = client.get("/sales")
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 2

