from types import SimpleNamespace

import pytest

from app import assistant
from app.assistant import Diagnosis, Evidence, NextStep
from app.store import SearchResult

CONTEXT = {"logs": ["ERROR widget  is broken"]}
DOCUMENT = SearchResult(1, "runbooks/demo", "Demo", "Replace the widget.",
                        {"date": "2026-01-01", "service": "demo"}, 0.5)


def make_diagnosis(source: str = "C1", quote: str = "widget is broken") -> Diagnosis:
    return Diagnosis(
        verdict="diagnosed", likely_cause="broken widget", confidence="high",
        evidence=[Evidence(source_id=source, quote=quote, explanation="")],
        next_steps=[NextStep(action="replace it", source_id="K1")],
        commands=[], missing_information=[],
    )


class FakeClient:
    """Stands in for the model API, so tests cost nothing."""

    def __init__(self, output: Diagnosis | None, stop_reason: str = "end_turn"):
        self.requests: list[dict] = []
        self.response = SimpleNamespace(
            parsed_output=output, stop_reason=stop_reason,
            usage=SimpleNamespace(input_tokens=1000, output_tokens=100),
        )
        self.messages = SimpleNamespace(parse=self.parse)

    def parse(self, **request):
        self.requests.append(request)
        return self.response


def run(client: FakeClient) -> assistant.Answer:
    return assistant.diagnose("alert", CONTEXT, [DOCUMENT], "claude-opus-5-6", client)


def test_valid_answer_keeps_evidence_and_names_sources():
    client = FakeClient(make_diagnosis())
    answer = run(client)
    assert answer.diagnosis.verdict == "diagnosed"
    assert answer.sources == {"C1": "[logs] ERROR widget  is broken", "K1": "runbooks/demo"}
    assert answer.warnings == []
    assert answer.usage.cost_usd == pytest.approx(0.006)
    assert "Replace the widget." in client.requests[0]["messages"][0]["content"]


@pytest.mark.parametrize(
    ("source", "quote"),
    [("C99", "widget is broken"), ("C1", "made up quote"), ("C1", " "),
     ("K1", "Replace the widget.")],
)
def test_no_live_evidence_becomes_unclear(source, quote):
    answer = run(FakeClient(make_diagnosis(source, quote)))
    assert answer.diagnosis.verdict == "unclear"
    assert answer.diagnosis.confidence == "low"
    assert answer.diagnosis.missing_information


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_incomplete_answers_are_errors(stop_reason):
    with pytest.raises(assistant.AssistantError, match=stop_reason):
        run(FakeClient(None, stop_reason))


def test_unknown_model_has_no_cost():
    assert assistant.estimate_cost("some-other-model", 1, 1) is None
