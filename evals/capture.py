"""Inject a fault, record what the cluster shows, then reset.

Evaluations read these files, so they are repeatable and need no cluster.

Usage: python -m evals.capture 1 2 3 --seconds 45
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from app.context import collect_context
from faults.__main__ import FAULTS, inject
from shoplite import cluster
from shoplite.traffic import SHOP_URL, send_traffic

CONTEXTS = Path(__file__).parent / "contexts"
SERVICES = ("web", "payments", "db")


def capture(number: int, seconds: float) -> None:
    cluster.reset()
    send_traffic(SHOP_URL, 5, 0.5)
    inject(number)
    results, durations = send_traffic(SHOP_URL, seconds, 0.5)
    recording = {
        "captured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        # For the person writing the alert. The assistant never sees this part.
        "traffic": {
            "outcomes": dict(results),
            "average_visit_seconds": round(sum(durations) / len(durations), 2),
        },
        "contexts": {service: collect_context(service) for service in SERVICES},
    }
    path = CONTEXTS / f"fault-{number:02}.json"
    path.write_text(json.dumps(recording, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {path.name}: {recording['traffic']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("faults", nargs="+", type=int, choices=sorted(FAULTS))
    parser.add_argument("--seconds", type=float, default=45)
    args = parser.parse_args()
    try:
        for number in args.faults:
            capture(number, args.seconds)
    finally:
        cluster.reset()


if __name__ == "__main__":
    main()
