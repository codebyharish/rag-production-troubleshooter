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
