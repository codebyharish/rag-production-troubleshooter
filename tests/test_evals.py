import pytest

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
