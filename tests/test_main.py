from contextlib import nullcontext

import psycopg
import pytest
from fastapi.testclient import TestClient

from app import main
from app.assistant import Answer, AssistantError, Diagnosis, Usage
from app.config import Settings
from app.context import ContextError

ANSWER = Answer(
    Diagnosis(verdict="unclear", likely_cause="", confidence="low", evidence=[],
              next_steps=[], commands=[], missing_information=["logs"]),
    {}, [], 0, Usage("test-model", 1, 1, 0.1, None),
)
REQUEST = {"alert": "payments pods restarting", "service": "payments"}


def fail(error: Exception):
    def function(*args, **kwargs):
        raise error

    return function


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "load_settings", lambda: Settings("unused", "test-model", "vector"))
    monkeypatch.setattr(main, "collect_context", lambda service: {"logs": ["line"]})
    monkeypatch.setattr(main, "connect", lambda url: nullcontext())
    monkeypatch.setattr(main, "retrieve", lambda *args: [])
    monkeypatch.setattr(main, "diagnose", lambda *args: ANSWER)
    return TestClient(main.app)


def test_page_is_served(client):
    response = client.get("/")
    assert response.headers["content-type"].startswith("text/html")
    assert "Production troubleshooter" in response.text


def test_returns_the_answer(client):
    response = client.post("/diagnose", json=REQUEST)
    assert response.status_code == 200
    assert response.json()["diagnosis"]["missing_information"] == ["logs"]


def test_still_answers_when_the_cluster_is_unreachable(client, monkeypatch):
    monkeypatch.setattr(main, "collect_context", fail(ContextError("down")))
    assert client.post("/diagnose", json=REQUEST).status_code == 200


@pytest.mark.parametrize(
    ("function", "error", "status"),
    [("connect", psycopg.OperationalError("down"), 503),
     ("diagnose", AssistantError("refusal"), 502)],
)
def test_failures_have_clear_status_codes(client, monkeypatch, function, error, status):
    monkeypatch.setattr(main, function, fail(error))
    assert client.post("/diagnose", json=REQUEST).status_code == status


@pytest.mark.parametrize("service", ["--all-namespaces", "a b", ""])
def test_rejects_bad_service_names(client, service):
    assert client.post("/diagnose", json=REQUEST | {"service": service}).status_code == 422
