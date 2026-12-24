from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from shoplite.payments import app as payments


@pytest.fixture
def client(monkeypatch):
    for name in payments.REQUIRED_SETTINGS:
        monkeypatch.setenv(name, "test")
    with TestClient(payments.app) as test_client:
        yield test_client


def payment(amount: int = 1200) -> dict:
    return {"order_id": str(uuid4()), "amount_cents": amount}


def test_saves_payment(client, monkeypatch):
    saved = []
    monkeypatch.setattr(payments, "save_order", lambda settings, order: saved.append(order))
    response = client.post("/payments", json=payment(1200))
    assert response.status_code == 201
    assert saved[0].amount_cents == 1200


@pytest.mark.parametrize("amount", [0, -5])
def test_rejects_bad_amount(client, amount):
    assert client.post("/payments", json=payment(amount)).status_code == 422


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (psycopg.OperationalError("connection refused"), 503),
        (psycopg.errors.UniqueViolation("duplicate"), 409),
    ],
)
def test_database_errors(client, monkeypatch, error, status):
    def fail(settings, order):
        raise error

    monkeypatch.setattr(payments, "save_order", fail)
    assert client.post("/payments", json=payment()).status_code == status


def test_missing_setting_is_named(monkeypatch):
    for name in payments.REQUIRED_SETTINGS:
        monkeypatch.setenv(name, "test")
    monkeypatch.delenv("DB_HOST")
    with pytest.raises(RuntimeError, match="DB_HOST"):
        payments.load_db_settings()
