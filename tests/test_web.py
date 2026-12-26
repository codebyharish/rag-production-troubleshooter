import httpx
import pytest
from fastapi.testclient import TestClient

from shoplite.web import app as web


@pytest.fixture
def client():
    return TestClient(web.app)


def fake_payments(monkeypatch, status: int) -> list[dict]:
    calls = []

    def post(url, json, timeout):
        calls.append(json)
        return httpx.Response(status, request=httpx.Request("POST", url))

    monkeypatch.setattr(web.httpx, "post", post)
    return calls


def test_product_pages(client):
    assert "Coffee mug" in client.get("/").text
    assert client.get("/products/1").status_code == 200
    assert client.get("/products/999").status_code == 404


def test_checkout_charges_cart_total_and_empties_cart(client, monkeypatch):
    calls = fake_payments(monkeypatch, 201)
    client.post("/cart/items/1")
    assert "$16.50" in client.post("/cart/items/2").text
    assert client.post("/checkout").status_code == 200
    assert calls[0]["amount_cents"] == 1650
    assert "empty" in client.get("/cart").text


def test_checkout_reports_payment_failure(client, monkeypatch):
    fake_payments(monkeypatch, 503)
    client.post("/cart/items/1")
    response = client.post("/checkout")
    assert response.status_code == 502
    assert "Payment failed" in response.text
    assert "Coffee mug" in client.get("/cart").text


def test_remove_takes_one_piece_out_of_the_cart(client):
    client.post("/cart/items/1")
    client.post("/cart/items/1")
    assert "$12.00</div>" in client.post("/cart/items/1/remove").text
    assert "empty" in client.post("/cart/items/1/remove").text
    assert client.post("/cart/items/1/remove").status_code == 200


def test_every_product_has_details_and_a_drawing():
    assert web.DETAILS.keys() == web.PRODUCTS.keys()
    assert all(f'id="p{product_id}"' in web.LAYOUT for product_id in web.PRODUCTS)


def test_empty_cart_cannot_check_out(client):
    assert client.post("/checkout").status_code == 400


def test_bad_cart_cookie_is_ignored(client):
    client.cookies.set("cart", "abc.999.-1.2")
    assert "Notebook" in client.get("/cart").text
