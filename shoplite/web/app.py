"""ShopLite web service: product pages, a cart stored in a cookie, and checkout."""

import logging
import os
from collections import Counter
from pathlib import Path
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
    4: ("Water bottle", 1800),
    5: ("Pencil set", 750),
    6: ("Wall clock", 2900),
}
# product id -> background colour and a short description
DETAILS: dict[int, tuple[str, str]] = {
    1: ("#e4472b", "Holds a large coffee. Safe in the dishwasher."),
    2: ("#ffc629", "120 lined pages with an elastic band to keep it shut."),
    3: ("#1c5c45", "A warm light on an arm that bends where you need it."),
    4: ("#7cc4e8", "Keeps water cold through a long afternoon."),
    5: ("#f2a7bd", "Three coloured pencils in a desk cup."),
    6: ("#b9a5e8", "Easy to read from across the room, and it does not tick."),
}
LAYOUT = (Path(__file__).parent / "layout.html").read_text(encoding="utf-8")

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


def page(title: str, body: str, cart_count: int = 0, status: int = 200) -> HTMLResponse:
    html = LAYOUT.replace("{{title}}", title).replace("{{count}}", str(cart_count))
    return HTMLResponse(html.replace("{{body}}", body), status_code=status)


def picture(product_id: int) -> str:
    """The drawings are in layout.html, so a page needs no extra requests."""
    return f'<svg aria-hidden="true"><use href="#p{product_id}"/></svg>'


def add_button(product_id: int) -> str:
    return (f'<form method="post" action="/cart/items/{product_id}" data-add>'
            "<button>Add to cart</button></form>")


def save_cart(items: list[int]) -> RedirectResponse:
    # 303 tells the browser to load the cart page with a GET request.
    response = RedirectResponse("/cart", status_code=303)
    response.set_cookie(CART_COOKIE, ".".join(map(str, items)), httponly=True, samesite="lax")
    return response


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def product_list(request: Request) -> HTMLResponse:
    cards = "".join(
        f'<article><a class="picture" href="/products/{product_id}" aria-label="{name}"'
        f' style="--colour: {DETAILS[product_id][0]}">{picture(product_id)}</a>'
        f'<div class="line"><a href="/products/{product_id}">{name}</a>'
        f"<span>{dollars(price)}</span></div>{add_button(product_id)}</article>"
        for product_id, (name, price) in PRODUCTS.items()
    )
    return page("Products", f'<h1>Things for your desk</h1><div class="grid">{cards}</div>',
                len(read_cart(request)))


@app.get("/products/{product_id}")
def product_page(product_id: int, request: Request) -> HTMLResponse:
    if product_id not in PRODUCTS:
        raise HTTPException(404, "product not found")
    name, price = PRODUCTS[product_id]
    colour, description = DETAILS[product_id]
    return page(
        name,
        f'<div class="product"><div class="picture" style="--colour: {colour}">'
        f"{picture(product_id)}</div><div><h1>{name}</h1>"
        f'<p class="price">{dollars(price)}</p><p>{description}</p>{add_button(product_id)}'
        '<p><a href="/">All products</a></p></div></div>',
        len(read_cart(request)),
    )


@app.post("/cart/items/{product_id}")
def add_to_cart(product_id: int, request: Request) -> RedirectResponse:
    if product_id not in PRODUCTS:
        raise HTTPException(404, "product not found")
    items = read_cart(request)
    if len(items) >= MAX_CART_ITEMS:
        raise HTTPException(400, "cart is full")
    return save_cart([*items, product_id])


@app.post("/cart/items/{product_id}/remove")
def remove_from_cart(product_id: int, request: Request) -> RedirectResponse:
    """Remove one piece of a product. Do nothing if it is not in the cart."""
    items = read_cart(request)
    if product_id in items:
        items.remove(product_id)
    return save_cart(items)


def cart_row(product_id: int, amount: int) -> str:
    name, price = PRODUCTS[product_id]
    action = f"/cart/items/{product_id}"
    return (
        f'<div class="row"><div class="picture" style="--colour: {DETAILS[product_id][0]}">'
        f"{picture(product_id)}</div><div><b>{name}</b><br>{dollars(price)}</div>"
        f'<div class="amount"><form method="post" action="{action}/remove">'
        f'<button aria-label="Remove one {name}">&minus;</button></form><b>{amount}</b>'
        f'<form method="post" action="{action}">'
        f'<button aria-label="Add one {name}">+</button></form></div>'
        f"<div>{dollars(price * amount)}</div></div>"
    )


@app.get("/cart")
def show_cart(request: Request) -> HTMLResponse:
    items = read_cart(request)
    if not items:
        return page("Cart", '<h1>Your cart is empty</h1><a class="button" href="/">'
                            "See the products</a>")
    rows = "".join(cart_row(product_id, amount) for product_id, amount in Counter(items).items())
    return page(
        "Cart",
        f'<div class="narrow"><h1>Your cart</h1>{rows}'
        f'<div class="total"><span>Total</span><span>{dollars(cart_total(items))}</span></div>'
        '<form method="post" action="/checkout" data-pay><button>Pay now</button></form></div>',
        len(items),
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
        return page(
            "Payment failed",
            '<div class="narrow"><div class="notice" style="--colour: #a12622">'
            "<h1>Payment failed</h1><p>We could not take your payment. Your cart is still here, "
            f"so you can try again.</p></div><dl><dt>Error</dt><dd>502</dd><dt>Order</dt>"
            f'<dd>{order_id}</dd></dl><a class="button" href="/cart">Back to cart</a></div>',
            len(items),
            status=502,
        )
    log.info("checkout ok order_id=%s", order_id)
    result = page(
        "Thank you",
        '<div class="narrow"><div class="notice" style="--colour: #1c5c45"><h1>Thank you</h1>'
        f"<p>Your order is paid.</p></div><dl><dt>Order</dt><dd>{order_id}</dd><dt>Items</dt>"
        f"<dd>{len(items)}</dd><dt>Total</dt><dd>{dollars(cart_total(items))}</dd></dl>"
        '<a class="button" href="/">Keep shopping</a></div>',
    )
    result.delete_cookie(CART_COOKIE)
    return result
