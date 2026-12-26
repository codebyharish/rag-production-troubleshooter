"""Inject a fault, record what the cluster shows, then reset.

Evaluations read these files, so they are repeatable and need no cluster.

Usage:
    python -m evals.capture 1 2 3 --seconds 45
    python -m evals.capture healthy recovered      # nothing is broken, for trick cases
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from app.context import collect_context
from faults.__main__ import FAULTS, inject
from shoplite import cluster
from shoplite.cluster import kubectl
from shoplite.traffic import SHOP_URL, send_traffic

CONTEXTS = Path(__file__).parent / "contexts"
SERVICES = ("web", "payments", "db")


def recover() -> None:
    """Break payments, then undo it: old warnings stay, but nothing is wrong now."""
    inject(1)
    send_traffic(SHOP_URL, 20, 0.5)
    kubectl("rollout", "undo", "deployment/payments")
    kubectl("rollout", "status", "deployment/payments", "--timeout=120s")


def capture(scenario: str, seconds: float) -> None:
    cluster.reset()
    send_traffic(SHOP_URL, 5, 0.5)
    if scenario == "recovered":
        recover()
    elif scenario != "healthy":
        inject(int(scenario))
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
    name = f"fault-{int(scenario):02}" if scenario.isdigit() else scenario
    path = CONTEXTS / f"{name}.json"
    path.write_text(json.dumps(recording, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {path.name}: {recording['traffic']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenarios", nargs="+",
                        choices=[*map(str, sorted(FAULTS)), "healthy", "recovered"])
    parser.add_argument("--seconds", type=float, default=45)
    args = parser.parse_args()
    try:
        for scenario in args.scenarios:
            capture(scenario, args.seconds)
    finally:
        cluster.reset()


if __name__ == "__main__":
    main()
