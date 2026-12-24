import json

import pytest

from faults import __main__ as faults


@pytest.fixture
def calls(monkeypatch):
    recorded = []
    monkeypatch.setattr(faults, "kubectl", lambda *args, **kwargs: recorded.append(args))
    monkeypatch.setattr(faults.cluster, "kubectl", lambda *args, **kwargs: recorded.append(args))
    monkeypatch.setattr(faults.cluster, "build_image", lambda *args: None)
    return recorded


def test_first_ten_faults_exist():
    assert sorted(faults.FAULTS)[:10] == list(range(1, 11))


@pytest.mark.parametrize("number", sorted(faults.FAULTS))
def test_every_fault_changes_something(calls, number):
    faults.inject(number)
    assert calls


def test_patch_names_the_container(calls):
    faults.patch_container("payments", {"image": "x"})
    containers = json.loads(calls[0][-1])["spec"]["template"]["spec"]["containers"]
    assert containers == [{"name": "payments", "image": "x"}]
