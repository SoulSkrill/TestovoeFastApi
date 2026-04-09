from __future__ import annotations

from datetime import date, timedelta


def _sale_payload(**overrides: object) -> dict:
    payload = {
        "order_id": "ORD-001",
        "marketplace": "ozon",
        "product_name": "USB-C Cable",
        "quantity": 3,
        "price": 450.0,
        "cost_price": 120.0,
        "status": "delivered",
        "sold_at": "2025-03-15",
    }
    payload.update(overrides)
    return payload


def test_create_sales_and_list_with_filters(client) -> None:
    batch = [
        _sale_payload(order_id="ORD-001", marketplace="ozon"),
        _sale_payload(order_id="ORD-002", marketplace="ozon", status="returned"),
        _sale_payload(order_id="ORD-003", marketplace="wildberries"),
    ]
    create_response = client.post("/sales", json=batch)
    assert create_response.status_code == 201
    assert create_response.json() == {"added": 3}

    list_response = client.get("/sales", params={"marketplace": "ozon", "page": 1, "page_size": 1})
    assert list_response.status_code == 200
    body = list_response.json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["marketplace"] == "ozon"


def test_create_sales_validation_error_future_date(client) -> None:
    future_date = (date.today() + timedelta(days=1)).isoformat()
    payload = [_sale_payload(sold_at=future_date)]

    response = client.post("/sales", json=payload)
    assert response.status_code == 422
    assert "sold_at" in response.text

