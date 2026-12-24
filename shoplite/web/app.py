"""ShopLite web service: product pages, a cart stored in a cookie, and checkout."""

import logging
import os
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s web %(message)s")
# httpx logs every request at INFO, which would repeat our own log lines.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("web")
# Health checks run every few seconds and would bury the useful log lines.
logging.getLogger("uvicorn.access").addFilter(
    lambda record: "/healthz" not in record.getMessage()
)

PAYMENTS_URL = os.environ.get("PAYMENTS_URL", "http://localhost:8001")
CART_COOKIE = "cart"
MAX_CART_ITEMS = 50

# product id -> (name, price in cents)
PRODUCTS: dict[int, tuple[str, int]] = {
    1: ("Coffee mug", 1200),
    2: ("Notebook", 450),
    3: ("Desk lamp", 3500),
}

app = FastAPI(title="ShopLite web")


def read_cart(request: Request) -> list[int]:
    """Read product ids from the cookie, ignoring anything we did not put there."""
    parts = request.cookies.get(CART_COOKIE, "").split(".")
    items = [int(part) for part in parts if part.isascii() and part.isdigit()]
    return [item for item in items if item in PRODUCTS][:MAX_CART_ITEMS]


def cart_total(items: list[int]) -> int:
    return sum(PRODUCTS[item][1] for item in items)


def dollars(cents: int) -> str:
    return f"${cents / 100:.2f}"


def page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><title>{title} - ShopLite</title><h1>{title}</h1>{body}"
        '<p><a href="/">Products</a> | <a href="/cart">Cart</a></p>'
    )


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def product_list() -> HTMLResponse:
    rows = "".join(
        f'<li><a href="/products/{product_id}">{name}</a> {dollars(price)}</li>'
        for product_id, (name, price) in PRODUCTS.items()
    )
    return page("Products", f"<ul>{rows}</ul>")


@app.get("/products/{product_id}")
def product_page(product_id: int) -> HTMLResponse:
    if product_id not in PRODUCTS:
        raise HTTPException(404, "product not found")
    name, price = PRODUCTS[product_id]
    return page(
        name,
        f'<p>{dollars(price)}</p><form method="post" action="/cart/items/{product_id}">'
        "<button>Add to cart</button></form>",
    )


@app.post("/cart/items/{product_id}")
def add_to_cart(product_id: int, request: Request) -> RedirectResponse:
    if product_id not in PRODUCTS:
        raise HTTPException(404, "product not found")
    items = read_cart(request)
    if len(items) >= MAX_CART_ITEMS:
        raise HTTPException(400, "cart is full")
    # 303 tells the browser to load the cart page with a GET request.
    response = RedirectResponse("/cart", status_code=303)
    response.set_cookie(
        CART_COOKIE, ".".join(map(str, [*items, product_id])), httponly=True, samesite="lax"
    )
    return response


@app.get("/cart")
def show_cart(request: Request) -> HTMLResponse:
    items = read_cart(request)
    if not items:
        return page("Cart", "<p>Your cart is empty.</p>")
    rows = "".join(f"<li>{PRODUCTS[item][0]} {dollars(PRODUCTS[item][1])}</li>" for item in items)
    return page(
        "Cart",
        f"<ul>{rows}</ul><p>Total: {dollars(cart_total(items))}</p>"
        '<form method="post" action="/checkout"><button>Pay</button></form>',
    )


@app.post("/checkout")
def checkout(request: Request) -> HTMLResponse:
    items = read_cart(request)
    if not items:
        raise HTTPException(400, "cart is empty")
    order_id = str(uuid4())
    payment = {"order_id": order_id, "amount_cents": cart_total(items)}
    try:
        response = httpx.post(f"{PAYMENTS_URL}/payments", json=payment, timeout=5)
        response.raise_for_status()
    except httpx.HTTPError as error:
        log.error("checkout failed order_id=%s: %s: %s", order_id, type(error).__name__, error)
        raise HTTPException(502, "payment failed, please try again") from error
    log.info("checkout ok order_id=%s", order_id)
    result = page("Thank you", f"<p>Order {order_id} is paid.</p>")
    result.delete_cookie(CART_COOKIE)
    return result
