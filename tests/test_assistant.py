import json

import httpx
import pytest

from app import assistant
from app.assistant import Diagnosis, Evidence, NextStep
from app.store import SearchResult

CONTEXT = {"logs": ["ERROR widget  is broken"]}
DOCUMENT = SearchResult(1, "runbooks/demo", "Demo", "Replace the widget.",
                        {"date": "2026-01-01", "service": "demo"}, 0.5)


def make_diagnosis(
    source: str = "C1", quote: str = "widget is broken", shows: str = "problem"
) -> Diagnosis:
    return Diagnosis(
        verdict="diagnosed", likely_cause="broken widget", confidence="high",
        evidence=[Evidence(source_id=source, quote=quote, explanation="", shows=shows)],
        next_steps=[NextStep(action="replace it", source_id="K1")],
        commands=[], missing_information=[],
    )


class FakeClient(httpx.Client):
    """Stands in for Ollama, so tests are fast and need no model."""

    def __init__(self, content: str, done_reason: str = "stop", status: int = 200):
        self.requests: list[dict] = []
        body = {"message": {"content": content}, "done_reason": done_reason,
                "prompt_eval_count": 1000, "eval_count": 100}

        def reply(request: httpx.Request) -> httpx.Response:
            self.requests.append(json.loads(request.content))
            return httpx.Response(status, json=body)

        super().__init__(base_url="http://test", transport=httpx.MockTransport(reply))


def run(client: httpx.Client) -> assistant.Answer:
    return assistant.diagnose("alert", CONTEXT, [DOCUMENT], "test-model", client)


def test_valid_answer_keeps_evidence_and_names_sources():
    client = FakeClient(make_diagnosis().model_dump_json())
    answer = run(client)
    assert answer.diagnosis.verdict == "diagnosed"
    assert answer.sources == {"C1": "[logs] ERROR widget  is broken", "K1": "runbooks/demo"}
    assert answer.warnings == []
    assert (answer.usage.input_tokens, answer.usage.output_tokens) == (1000, 100)
    assert answer.live_lines == sum(len(lines) for lines in CONTEXT.values())
    assert answer.documents == (DOCUMENT.doc_id,)
    assert "Replace the widget." in client.requests[0]["messages"][1]["content"]


@pytest.mark.parametrize(
    ("source", "quote"),
    [("C99", "widget is broken"), ("C1", "made up quote"), ("C1", " "),
     ("K1", "Replace the widget.")],
)
def test_no_live_evidence_becomes_unclear(source, quote):
    answer = run(FakeClient(make_diagnosis(source, quote).model_dump_json()))
    assert answer.diagnosis.verdict == "unclear"
    assert answer.diagnosis.confidence == "low"
    assert answer.diagnosis.missing_information


def test_normal_evidence_cannot_support_a_diagnosis():
    diagnosis = make_diagnosis(shows="normal")
    answer = run(FakeClient(diagnosis.model_dump_json()))
    assert answer.diagnosis.verdict == "unclear"
    assert len(answer.diagnosis.evidence) == 1


def test_model_writes_evidence_before_the_verdict():
    fields = list(assistant.build_request("m", "p")["format"]["properties"])
    assert fields.index("evidence") < fields.index("verdict")
    assert fields.index("verdict") < fields.index("missing_information")


def test_cut_off_answer_is_an_error():
    with pytest.raises(assistant.AssistantError, match="length"):
        run(FakeClient("{", "length"))


def test_wrong_format_is_an_error():
    with pytest.raises(assistant.AssistantError, match="expected format"):
        run(FakeClient('{"verdict": "maybe"}'))


def test_ollama_error_is_reported():
    with pytest.raises(assistant.AssistantError, match="404"):
        run(FakeClient("", status=404))


def test_ollama_not_running_is_reported():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(refuse))
    with pytest.raises(assistant.AssistantError, match="Is it running"):
        run(client)
