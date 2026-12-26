import pytest

from app.assistant import Answer, Diagnosis, Usage
from evals import run
from evals.run import Case, CaseResult

FAULT = Case("a", "fault", "web", "alert", "x.json", "doc", (("red", "crimson"), ("ball",)))
TRICK = Case("b", "trick", "web", "alert", "x.json")


@pytest.mark.parametrize(
    ("case", "verdict", "cause", "outcome"),
    [
        (FAULT, "diagnosed", "A Crimson ball", "correct"),
        (FAULT, "diagnosed", "A red box", "wrong"),
        (FAULT, "unclear", "", "unclear"),
        (TRICK, "unclear", "", "correct"),
        (TRICK, "diagnosed", "A red ball", "wrong"),
    ],
)
def test_judge(case, verdict, cause, outcome):
    assert run.judge(case, verdict, cause) == outcome


def test_summary_counts_errors_as_not_correct():
    summary = run.summarise([
        CaseResult("a", "fault", [], True, "correct", evidence_kept=3, evidence_rejected=1),
        CaseResult("b", "fault", [], False, "error"),
        CaseResult("c", "trick", [], None, "wrong"),
    ])
    assert summary["hit rate (top 3)"] == "1/2 (50%)"
    assert summary["diagnosis accuracy"] == "1/2 (50%)"
    assert summary["quotes found in source"] == "3/4 (75%)"
    assert summary["wrong on trick cases"] == "1/1 (100%)"


def test_blank_template_is_not_a_valid_case():
    template = (run.FOLDER / "cases" / "_template.toml").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="required"):
        run.parse_case(run.tomllib.loads(template), "template")


def test_results_keep_every_run(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "FOLDER", tmp_path)
    results = [CaseResult("a", "fault", ["doc"], True)]
    for note in ("first", "second"):
        run.save(results, run.summarise(results), "vector", "-", note)
    text = (tmp_path / "results.md").read_text(encoding="utf-8")
    assert "first" in text
    assert "second" in text


def test_hidden_sections_are_empty(tmp_path):
    recording = {"contexts": {"web": {"logs": ["secret clue"], "pods": ["pod web"]}}}
    (tmp_path / "x.json").write_text(run.json.dumps(recording), encoding="utf-8")
    case = Case("c", "trick", "web", "alert", "x.json", hide=("logs",))
    assert run.load_context(case, tmp_path) == {"logs": [], "pods": ["pod web"]}


def test_unknown_hidden_section_is_rejected():
    data = {"id": "a", "kind": "trick", "service": "web", "alert": "b", "context": "c",
            "hide": ["log"]}
    with pytest.raises(ValueError, match="hide"):
        run.parse_case(data, "typo")


@pytest.mark.parametrize("case", run.load_cases(run.FOLDER / "cases"), ids=lambda case: case.id)
def test_every_case_has_a_recording(case):
    assert run.load_context(case, run.FOLDER / "contexts")


def test_full_answer_is_saved():
    diagnosis = Diagnosis(verdict="unclear", likely_cause="not known", confidence="low",
                          evidence=[], next_steps=[], commands=[], missing_information=["logs"])
    answer = Answer(diagnosis, {}, ["a warning"], 0, Usage("test-model", 1, 1, 1.0, 0.0))
    result = CaseResult("b", "trick", [])
    run.record_answer(result, TRICK, answer)
    assert result.outcome == "correct"
    assert result.answer["missing_information"] == ["logs"]
    assert result.warnings == ["a warning"]


def test_progress_is_kept_only_for_the_same_run(tmp_path):
    path = tmp_path / "progress.jsonl"
    result = CaseResult("a", "fault", ["doc"], True, "correct")
    path.write_text(f'{{"key": "same"}}\n{run.json.dumps(run.asdict(result))}\n', encoding="utf-8")
    assert run.load_progress(path, "same") == {"a": result}
    with pytest.raises(SystemExit, match="changed"):
        run.load_progress(path, "different")


def test_no_progress_file_means_a_fresh_start(tmp_path):
    assert run.load_progress(tmp_path / "missing.jsonl", "key") == {}
