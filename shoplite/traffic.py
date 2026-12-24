"""Send steady shopping traffic to ShopLite, so failures show up in the logs.

Usage: python -m shoplite.traffic --seconds 60
"""

import argparse
import random
import time
from collections import Counter

import httpx

# Not "localhost": Windows tries IPv6 for that first, which adds two seconds.
SHOP_URL = "http://127.0.0.1:8080"


def shop_once(base_url: str) -> str:
    """Browse, add one product and pay. Returns "ok" or a short failure reason."""
    product = random.randint(1, 3)
    try:
        # A new client each time means a new customer with an empty cart.
        with httpx.Client(base_url=base_url, timeout=8, follow_redirects=True) as client:
            for method, path in (
                ("GET", "/"),
                ("GET", f"/products/{product}"),
                ("POST", f"/cart/items/{product}"),
                ("POST", "/checkout"),
            ):
                response = client.request(method, path)
                if response.is_error:
                    return f"{method} {path} -> {response.status_code}"
    except httpx.HTTPError as error:
        return type(error).__name__
    return "ok"


def send_traffic(base_url: str, seconds: float, pause: float) -> tuple[Counter[str], list[float]]:
    results: Counter[str] = Counter()
    durations: list[float] = []
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        start = time.monotonic()
        results[shop_once(base_url)] += 1
        durations.append(time.monotonic() - start)
        time.sleep(pause)
    return results, durations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=SHOP_URL)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--pause", type=float, default=0.5)
    args = parser.parse_args()
    results, durations = send_traffic(args.url, args.seconds, args.pause)
    for outcome, count in results.most_common():
        print(f"{count:5}  {outcome}")
    print(f"average visit: {sum(durations) / len(durations):.2f}s")


if __name__ == "__main__":
    main()
