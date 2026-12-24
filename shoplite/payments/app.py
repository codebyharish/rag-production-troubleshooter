"""ShopLite payments service: takes a payment request and stores the order."""

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import psycopg
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s payments %(message)s"
)
log = logging.getLogger("payments")
# Health checks run every few seconds and would bury the useful log lines.
logging.getLogger("uvicorn.access").addFilter(
    lambda record: "/healthz" not in record.getMessage()
)

# environment variable name -> psycopg connection argument
REQUIRED_SETTINGS = {
    "DB_HOST": "host",
    "DB_NAME": "dbname",
    "DB_USER": "user",
    "DB_PASSWORD": "password",
}


class PaymentRequest(BaseModel):
    order_id: UUID
    amount_cents: int = Field(gt=0, le=10_000_000)


def load_db_settings() -> dict[str, str]:
    """Read the database settings, failing fast if any are missing."""
    missing = [name for name in REQUIRED_SETTINGS if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
    settings = {arg: os.environ[name] for name, arg in REQUIRED_SETTINGS.items()}
    settings["port"] = os.environ.get("DB_PORT", "5432")
    return settings


def save_order(db_settings: dict[str, str], payment: PaymentRequest) -> None:
    """Insert one order. The connection commits on success and rolls back on error."""
    with psycopg.connect(**db_settings, connect_timeout=3) as conn:
        conn.execute(
            "INSERT INTO orders (order_id, amount_cents) VALUES (%s, %s)",
            (payment.order_id, payment.amount_cents),
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.db_settings = load_db_settings()
    log.info("started version=%s", os.environ.get("APP_VERSION", "dev"))
    yield


app = FastAPI(title="ShopLite payments", lifespan=lifespan)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """The process is alive. Deliberately does not check the database."""
    return {"status": "ok"}


@app.post("/payments", status_code=201)
def create_payment(payment: PaymentRequest, request: Request) -> dict[str, str]:
    try:
        save_order(request.app.state.db_settings, payment)
    except psycopg.errors.UniqueViolation:
        log.warning("duplicate order_id=%s", payment.order_id)
        raise HTTPException(409, "order already paid") from None
    except psycopg.Error as error:
        log.error("database error order_id=%s: %s", payment.order_id, error)
        raise HTTPException(503, "payment could not be saved") from error
    log.info("payment saved order_id=%s amount_cents=%s", payment.order_id, payment.amount_cents)
    return {"status": "paid", "order_id": str(payment.order_id)}
