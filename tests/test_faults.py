import pytest

from faults import __main__ as faults


@pytest.fixture
def calls(monkeypatch):
    recorded = []
    monkeypatch.setattr(faults, "kubectl", lambda *args, **kwargs: recorded.append(args))
    return recorded


def test_memory_fault_lowers_the_payments_limit(calls):
    faults.inject(1)
    assert "deployment/payments" in calls[0]
    assert "--limits=memory=32Mi" in calls[0]
