"""Break ShopLite on purpose, one fault at a time, and put it back.

Usage:
    python -m faults list
    python -m faults inject 1
    python -m faults reset
"""

import argparse
from collections.abc import Callable

from shoplite import cluster
from shoplite.cluster import kubectl

FAULTS: dict[int, tuple[str, Callable[[], None]]] = {}


def fault(number: int, title: str) -> Callable:
    """Register a function as the way to inject one fault from the catalogue."""

    def register(function: Callable[[], None]) -> Callable[[], None]:
        FAULTS[number] = (title, function)
        return function

    return register


@fault(1, "Out-of-memory kill")
def low_memory_limit() -> None:
    # Python plus FastAPI needs more than this just to start.
    kubectl("set", "resources", "deployment/payments",
            "--requests=memory=16Mi", "--limits=memory=32Mi")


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
