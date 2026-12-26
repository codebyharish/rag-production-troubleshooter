"""Collect live context from the cluster. Only reads, never changes anything.

Usage: python -m app.context payments
"""

import argparse
import json
import os
import re
import subprocess
from datetime import datetime

LOG_LINES = 100
MAX_EVENTS = 30
STARTUP_SECONDS = 30
READ_ONLY_VERBS = frozenset({"get", "logs"})
SERVICE_NAME = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")


class ContextError(RuntimeError):
    """The cluster could not be read."""


def read_cluster(*args: str) -> str:
    """Run one kubectl command, refusing any verb that could change the cluster."""
    if args[0] not in READ_ONLY_VERBS:
        raise ValueError(f"not a read-only command: {args[0]}")
    kube_context = os.environ.get("KUBE_CONTEXT", "kind-shoplite")
    command = ["kubectl", "--context", kube_context, "--namespace", "shoplite",
               "--request-timeout=10s", *args]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ContextError(f"kubectl did not run: {error}") from error
    if result.returncode != 0:
        raise ContextError(result.stderr.strip())
    return result.stdout


def read_items(*args: str) -> list[dict]:
    return json.loads(read_cluster("get", *args, "-o", "json"))["items"]


def describe_state(state: dict) -> str:
    """Turn {"waiting": {"reason": "CrashLoopBackOff"}} into one readable phrase."""
    for name, detail in state.items():
        parts = [name, detail.get("reason", "")]
        if "exitCode" in detail:
            parts.append(f"exit code {detail['exitCode']}")
        if detail.get("message"):
            parts.append(" ".join(detail["message"].split()))
        return " ".join(part for part in parts if part)
    return "unknown"


def pod_lines(pod: dict) -> list[str]:
    name = pod["metadata"]["name"]
    lines = [f"pod {name} phase={pod['status'].get('phase')}"]
    for status in pod["status"].get("containerStatuses", []):
        line = (
            f"pod {name} container={status['name']} ready={status['ready']} "
            f"restarts={status['restartCount']} state={describe_state(status['state'])}"
        )
        if status.get("lastState"):
            line += f" last_state={describe_state(status['lastState'])}"
        lines.append(line)
    for container in pod["spec"]["containers"]:
        resources = json.dumps(container.get("resources", {}), sort_keys=True)
        lines.append(f"pod {name} image={container['image']} resources={resources}")
    return lines


def event_time(event: dict) -> str:
    return (event.get("lastTimestamp") or event.get("eventTime")
            or event["metadata"]["creationTimestamp"])


def event_line(event: dict) -> str:
    target = event["involvedObject"]
    message = " ".join(event.get("message", "").split())
    return (f"{event_time(event)} {event['type']} {event['reason']} "
            f"{target['kind']}/{target['name']} x{event.get('count') or 1}: {message}")


def deploy_line(replica_set: dict) -> str:
    """A Deployment makes a new ReplicaSet for each release, so they are its history."""
    metadata = replica_set["metadata"]
    container = replica_set["spec"]["template"]["spec"]["containers"][0]
    revision = metadata.get("annotations", {}).get("deployment.kubernetes.io/revision", "?")
    return (f"{metadata['creationTimestamp']} {container['name']} revision={revision} "
            f"image={container['image']} running={replica_set['status'].get('replicas', 0)}")


def pod_logs(pod: dict) -> list[str]:
    """Last log lines, including the previous container if the pod has restarted."""
    name = pod["metadata"]["name"]
    statuses = pod["status"].get("containerStatuses", [])
    restarted = any(status["restartCount"] > 0 for status in statuses)
    lines: list[str] = []
    for label, flags in (("previous", ["--previous"]), ("current", [])):
        if label == "previous" and not restarted:
            continue
        try:
            text = read_cluster("logs", name, f"--tail={LOG_LINES}", *flags)
        except ContextError as error:
            lines.append(f"[{label}] logs not available: {error}")
            continue
        lines += [f"[{label}] {line}" for line in text.splitlines() if line.strip()]
    return lines[-LOG_LINES:]


def collect_context(service: str) -> dict[str, list[str]]:
    """Collect everything SPEC section 6 lists for one service."""
    if not SERVICE_NAME.fullmatch(service):
        raise ValueError(f"not a valid service name: {service!r}")
    pods = read_items("pods")
    affected = [p for p in pods if p["metadata"].get("labels", {}).get("app") == service]
    events = sorted(read_items("events"), key=event_time)[-MAX_EVENTS:]
    replica_sets = sorted(
        read_items("replicasets"), key=lambda item: item["metadata"]["creationTimestamp"]
    )
    return {
        "pods": [line for pod in pods for line in pod_lines(pod)],
        "logs": [line for pod in affected for line in pod_logs(pod)][-LOG_LINES:],
        "events": [event_line(event) for event in events],
        "deploys": [deploy_line(item) for item in replica_sets],
    }


def remove_startup_warnings(context: dict[str, list[str]]) -> dict[str, list[str]]:
    """Drop readiness warnings from normal pod starts, which look like a fault but are not.

    A warning goes only if it was last seen soon after the pod started and the pod is
    not unready now. If the start time is unknown, the warning stays.
    """
    unready = {line.split()[1] for line in context.get("pods", []) if "ready=False" in line}
    # An event line looks like: <time> <type> <reason> Pod/<name> x<count>: <message>
    events = [(line, line.split(maxsplit=4)) for line in context.get("events", [])]
    started = {parts[3]: datetime.fromisoformat(parts[0])
               for _, parts in events if parts[2] == "Started"}

    def is_startup_noise(line: str, parts: list[str]) -> bool:
        target = parts[3]
        if "Readiness probe failed" not in line or target not in started:
            return False
        age = (datetime.fromisoformat(parts[0]) - started[target]).total_seconds()
        return target.removeprefix("Pod/") not in unready and age <= STARTUP_SECONDS

    kept = [line for line, parts in events if not is_startup_noise(line, parts)]
    return {**context, "events": kept}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service")
    print(json.dumps(collect_context(parser.parse_args().service), indent=2))


if __name__ == "__main__":
    main()
