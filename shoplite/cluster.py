"""Create, reset and delete the local ShopLite cluster.

Usage: python -m shoplite.cluster up | reset | status | down
"""

import argparse
import json
import secrets
import subprocess
from pathlib import Path

CLUSTER = "shoplite"
NAMESPACE = "shoplite"
ROOT = Path(__file__).parent
MANIFESTS = ROOT / "k8s"
SERVICES = ("payments", "web")
VERSION = "0.1.0"


def run(*command: str, stdin: str | None = None, capture: bool = False) -> str:
    """Run a command and stop with an error if it fails."""
    result = subprocess.run(
        command, input=stdin, text=True, encoding="utf-8", check=True,
        stdout=subprocess.PIPE if capture else None,
    )
    return result.stdout if capture else ""


def kubectl(*args: str, stdin: str | None = None, capture: bool = False) -> str:
    """Run kubectl against the ShopLite cluster only, never another context."""
    return run(
        "kubectl", "--context", f"kind-{CLUSTER}", "--namespace", NAMESPACE, *args,
        stdin=stdin, capture=capture,
    )


def apply_object(kind: str, name: str, **fields: object) -> None:
    manifest = {"apiVersion": "v1", "kind": kind, "metadata": {"name": name}, **fields}
    kubectl("apply", "-f", "-", stdin=json.dumps(manifest))


def cluster_exists() -> bool:
    return CLUSTER in run("kind", "get", "clusters", capture=True).split()


def build_image(name: str, tag: str, folder: Path) -> None:
    """Build an image and copy it into the cluster, so no registry is needed."""
    image = f"shoplite/{name}:{tag}"
    run("docker", "build", "--quiet", "--provenance=false", "--tag", image, str(folder))
    run("kind", "load", "docker-image", image, "--name", CLUSTER)


def deploy() -> None:
    """Create the namespace, a random database password, and all services."""
    apply_object("Namespace", NAMESPACE)
    apply_object(
        "Secret", "db-credentials", stringData={"password": secrets.token_urlsafe(24)}
    )
    init_sql = (ROOT / "db" / "init.sql").read_text(encoding="utf-8")
    apply_object("ConfigMap", "db-init", data={"init.sql": init_sql})
    for name in ("db", *SERVICES):
        kubectl("apply", "-f", str(MANIFESTS / f"{name}.yaml"))
    # The first run also downloads the database image, which can take minutes.
    for name in ("db", *SERVICES):
        kubectl("rollout", "status", f"deployment/{name}", "--timeout=600s")


def reset() -> None:
    """Rebuild the namespace from scratch, so no trace of an old fault remains."""
    kubectl("delete", "namespace", NAMESPACE, "--ignore-not-found", "--wait=true")
    deploy()


def up() -> None:
    if not cluster_exists():
        run("kind", "create", "cluster", "--config", str(MANIFESTS / "kind.yaml"))
    for service in SERVICES:
        build_image(service, VERSION, ROOT / service)
    reset()
    print("ShopLite is running at http://localhost:8080")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["up", "reset", "status", "down"])
    action = parser.parse_args().action
    if action == "up":
        up()
    elif action == "reset":
        reset()
    elif action == "status":
        kubectl("get", "pods,services,events")
    else:
        run("kind", "delete", "cluster", "--name", CLUSTER)


if __name__ == "__main__":
    main()
