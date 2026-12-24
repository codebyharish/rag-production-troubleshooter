"""Create the read-only cluster account and save its login for the container.

The login lasts 24 hours. Usage: python -m app.reader_access
"""

import json
from pathlib import Path

from app.config import ROOT
from shoplite.cluster import CLUSTER, kubectl

OUTPUT = ROOT / ".cache" / "reader-kubeconfig.json"


def main() -> None:
    kubectl("--namespace=assistant", "apply", "-f", str(Path(__file__).parent / "reader.yaml"))
    token = kubectl("--namespace=assistant", "create", "token", "reader", "--duration=24h",
                    capture=True).strip()
    certificate = kubectl(
        "config", "view", "--raw", "--minify",
        "-o", "jsonpath={.clusters[0].cluster.certificate-authority-data}", capture=True,
    )
    # Inside Docker's "kind" network the cluster is reached by its container name.
    server = f"https://{CLUSTER}-control-plane:6443"
    config = {
        "apiVersion": "v1",
        "kind": "Config",
        "clusters": [{"name": "c", "cluster": {
            "server": server, "certificate-authority-data": certificate}}],
        "users": [{"name": "u", "user": {"token": token}}],
        "contexts": [{"name": "reader", "context": {"cluster": "c", "user": "u"}}],
        "current-context": "reader",
    }
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(config), encoding="utf-8")
    print(f"Saved a 24-hour read-only login to {OUTPUT}")


if __name__ == "__main__":
    main()
