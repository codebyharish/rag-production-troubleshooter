"""Break ShopLite on purpose, one fault at a time, and put it back.

Usage:
    python -m faults list
    python -m faults inject 1
    python -m faults reset
"""

import argparse
import json
from collections.abc import Callable
from pathlib import Path

from shoplite import cluster
from shoplite.cluster import kubectl

FAULTS: dict[int, tuple[str, Callable[[], None]]] = {}


def fault(number: int, title: str) -> Callable:
    """Register a function as the way to inject one fault from the catalogue."""

    def register(function: Callable[[], None]) -> Callable[[], None]:
        FAULTS[number] = (title, function)
        return function

    return register


def patch_container(name: str, changes: dict) -> None:
    """Change some fields of a deployment's only container and keep the rest."""
    patch = {"spec": {"template": {"spec": {"containers": [{"name": name, **changes}]}}}}
    kubectl("patch", "deployment", name, "--patch", json.dumps(patch))


@fault(1, "Out-of-memory kill")
def low_memory_limit() -> None:
    # Python plus FastAPI needs more than this just to start.
    kubectl("set", "resources", "deployment/payments",
            "--requests=memory=16Mi", "--limits=memory=32Mi")


@fault(2, "Crash loop from bad config")
def missing_setting() -> None:
    # The trailing "-" removes the variable.
    kubectl("set", "env", "deployment/payments", "DB_HOST-")


@fault(3, "Bad image tag")
def bad_image_tag() -> None:
    kubectl("set", "image", "deployment/payments", "payments=shoplite/payments:does-not-exist")


@fault(4, "Database refusing connections")
def database_down() -> None:
    kubectl("scale", "deployment/db", "--replicas=0")


@fault(5, "Wrong database password")
def wrong_password() -> None:
    cluster.apply_object("Secret", "db-credentials", stringData={"password": "wrong-password"})
    # Pods read the secret only when they start. The database keeps its old password.
    kubectl("rollout", "restart", "deployment/payments")


@fault(6, "Failing readiness probe")
def wrong_probe_path() -> None:
    patch_container("payments", {"readinessProbe": {"httpGet": {"path": "/ready", "port": 8000}}})


@fault(7, "CPU throttling")
def low_cpu_limit() -> None:
    kubectl("set", "resources", "deployment/web", "--requests=cpu=30m", "--limits=cpu=30m")


@fault(8, "Wrong service port")
def wrong_service_port() -> None:
    patch = {"spec": {"ports": [{"port": 80, "targetPort": 9999}]}}
    kubectl("patch", "service", "payments", "--patch", json.dumps(patch))


@fault(9, "Disk full on db volume")
def fill_database_disk() -> None:
    # dd stops with an error when the small, memory-backed volume is full.
    kubectl("exec", "deployment/db", "--", "sh", "-c",
            "dd if=/dev/zero of=/var/lib/postgresql/data/large-file bs=1M || true")
    # PostgreSQL reserves log files ahead of time, so small writes would still fit
    # for a while. Starting a new log file makes it need space now. This command
    # can lose its connection, because the database may stop when that fails.
    kubectl("exec", "deployment/db", "--", "sh", "-c",
            "psql -U shoplite -d shoplite -c 'SELECT pg_switch_wal()' || true")


@fault(10, "Bad deploy")
def bad_deploy() -> None:
    cluster.build_image("payments", "0.2.0", Path(__file__).parent / "bad_deploy")
    patch_container(
        "payments",
        {"image": "shoplite/payments:0.2.0", "env": [{"name": "APP_VERSION", "value": "0.2.0"}]},
    )


@fault(11, "Wrong payments address in web")
def wrong_payments_address() -> None:
    # The service is called "payments", so "payment" cannot be found by name.
    kubectl("set", "env", "deployment/web", "PAYMENTS_URL=http://payment")


@fault(12, "Failing liveness probe")
def wrong_liveness_path() -> None:
    patch_container("payments", {"livenessProbe": {
        "httpGet": {"path": "/alive", "port": 8000}, "initialDelaySeconds": 5, "periodSeconds": 3,
    }})


@fault(13, "Pod cannot be scheduled")
def oversized_request() -> None:
    # Asks for more memory than the node has. Nothing is used, because it never starts.
    kubectl("set", "resources", "deployment/payments",
            "--requests=memory=64Gi", "--limits=memory=64Gi")


@fault(14, "Missing database table")
def rename_orders_table() -> None:
    kubectl("exec", "deployment/db", "--", "psql", "-U", "shoplite", "-d", "shoplite",
            "-c", "ALTER TABLE orders RENAME TO orders_old")


@fault(15, "Missing secret")
def missing_secret() -> None:
    reference = {"secretKeyRef": {"name": "db-credentials-v2", "key": "password"}}
    patch_container("payments", {"env": [{"name": "DB_PASSWORD", "valueFrom": reference}]})


def inject(number: int) -> None:
    title, function = FAULTS[number]
    print(f"Injecting fault {number}: {title}")
    function()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("reset")
    commands.add_parser("inject").add_argument("number", type=int, choices=sorted(FAULTS))
    args = parser.parse_args()
    if args.command == "list":
        for number, (title, _) in sorted(FAULTS.items()):
            print(f"{number:3}  {title}")
    elif args.command == "inject":
        inject(args.number)
    else:
        cluster.reset()


if __name__ == "__main__":
    main()
