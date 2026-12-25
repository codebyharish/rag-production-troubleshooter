import pytest

from app import context


def test_refuses_commands_that_change_the_cluster():
    for verb in ("delete", "apply", "scale", "exec"):
        with pytest.raises(ValueError, match="read-only"):
            context.read_cluster(verb, "pods")


def test_rejects_service_names_that_look_like_options():
    with pytest.raises(ValueError, match="service name"):
        context.collect_context("--all-namespaces")


def test_pod_lines_show_why_a_container_stopped():
    pod = {
        "metadata": {"name": "payments-1"},
        "spec": {"containers": [{"image": "shoplite/payments:0.1.0"}]},
        "status": {
            "phase": "Running",
            "containerStatuses": [{
                "name": "payments", "ready": False, "restartCount": 3,
                "state": {"waiting": {"reason": "CrashLoopBackOff"}},
                "lastState": {"terminated": {"reason": "Error", "exitCode": 1}},
            }],
        },
    }
    text = "\n".join(context.pod_lines(pod))
    assert "restarts=3" in text
    assert "waiting CrashLoopBackOff" in text
    assert "last_state=terminated Error exit code 1" in text


def startup_context(ready: bool, warning_time: str) -> dict[str, list[str]]:
    return {
        "pods": [f"pod web-1 container=web ready={ready} restarts=0 state=running"],
        "events": [
            "2026-01-01T10:00:00Z Normal Started Pod/web-1 x1: Container started",
            f"2026-01-01T{warning_time}Z Warning Unhealthy Pod/web-1 x2: Readiness probe failed: x",
        ],
    }


def test_startup_warning_of_a_healthy_pod_is_removed():
    cleaned = context.remove_startup_warnings(startup_context(True, "10:00:05"))
    assert len(cleaned["events"]) == 1
    assert "Started" in cleaned["events"][0]


@pytest.mark.parametrize(("ready", "time"), [(False, "10:00:05"), (True, "10:05:00")])
def test_other_readiness_warnings_stay(ready, time):
    original = startup_context(ready, time)
    assert context.remove_startup_warnings(original) == original


def test_warning_stays_when_the_start_is_unknown():
    original = startup_context(True, "10:00:05")
    original["events"].pop(0)
    assert context.remove_startup_warnings(original) == original


def test_missing_context_is_allowed():
    assert context.remove_startup_warnings({}) == {"events": []}
