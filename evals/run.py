"""Score the assistant against the ground truth in evals/cases.

Usage:
    python -m evals.run --mode vector --retrieval-only --note "baseline"
    python -m evals.run --mode vector --note "baseline"

Without --retrieval-only every case makes one call to the local model, which is slow.
"""

import argparse
import json
import statistics
import tomllib
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.assistant import Answer, AssistantError, diagnose
from app.config import load_settings
from app.context import remove_startup_warnings
from app.retrieval import MODES, build_query, retrieve
from app.store import connect

FOLDER = Path(__file__).parent
TOP_K = 3
SECTIONS = frozenset({"pods", "logs", "events", "deploys"})


@dataclass(frozen=True)
class Case:
    id: str
    kind: str
    service: str
    alert: str
    context: str
    expected_document: str = ""
    must_mention: tuple[tuple[str, ...], ...] = ()
    hide: tuple[str, ...] = ()  # context sections to remove, as if they were not available


@dataclass
class CaseResult:
    id: str
    kind: str
    top_documents: list[str]
    retrieval_hit: bool | None = None
    outcome: str = "not run"  # correct, wrong, unclear or error
    likely_cause: str = ""
    evidence_kept: int = 0
    evidence_rejected: int = 0
    latency_seconds: float | None = None
    cost_usd: float | None = None
    error: str = ""
    answer: dict | None = None  # the full diagnosis after the citation check
    warnings: list[str] = field(default_factory=list)


def parse_case(data: dict, name: str) -> Case:
    if data.get("kind") not in ("fault", "trick"):
        raise ValueError(f"{name}: kind must be 'fault' or 'trick'")
    if not all(data.get(field) for field in ("id", "service", "alert", "context")):
        raise ValueError(f"{name}: id, service, alert and context are required")
    groups = tuple(
        tuple(term.lower() for term in group if term.strip())
        for group in data.get("must_mention", [])
    )
    if data["kind"] == "fault" and (
        not data.get("expected_document") or not groups or not all(groups)
    ):
        raise ValueError(f"{name}: fault cases need expected_document and must_mention")
    hide = tuple(data.get("hide", []))
    if not SECTIONS.issuperset(hide):
        raise ValueError(f"{name}: hide can only contain {sorted(SECTIONS)}")
    return Case(
        data["id"], data["kind"], data["service"], data["alert"], data["context"],
        data.get("expected_document", ""), groups, hide,
    )


def load_cases(folder: Path) -> list[Case]:
    cases = [
        parse_case(tomllib.loads(path.read_text(encoding="utf-8")), path.name)
        for path in sorted(folder.glob("*.toml")) if not path.name.startswith("_")
    ]
    if len({case.id for case in cases}) != len(cases):
        raise ValueError("two cases have the same id")
    return cases


def load_context(case: Case, folder: Path) -> dict[str, list[str]]:
    """Read the recording as one service sees it, without the sections the case hides."""
    recording = json.loads((folder / case.context).read_text(encoding="utf-8"))
    sections = recording["contexts"][case.service]
    return {name: [] if name in case.hide else lines for name, lines in sections.items()}


def judge(case: Case, verdict: str, likely_cause: str) -> str:
    """Return "correct", "wrong" or "unclear". For trick cases "unclear" is correct."""
    if verdict == "unclear":
        return "correct" if case.kind == "trick" else "unclear"
    if case.kind == "trick":
        return "wrong"
    cause = likely_cause.lower()
    matches = all(any(term in cause for term in group) for group in case.must_mention)
    return "correct" if matches else "wrong"


def record_answer(result: CaseResult, case: Case, answer: Answer) -> None:
    result.outcome = judge(case, answer.diagnosis.verdict, answer.diagnosis.likely_cause)
    result.likely_cause = answer.diagnosis.likely_cause
    result.answer = answer.diagnosis.model_dump()
    result.warnings = answer.warnings
    result.evidence_kept = len(answer.diagnosis.evidence)
    result.evidence_rejected = answer.rejected_evidence
    result.latency_seconds = answer.usage.latency_seconds
    result.cost_usd = answer.usage.cost_usd


def rate(part: int, whole: int) -> str:
    return f"{part}/{whole} ({part / whole:.0%})" if whole else "-"


def summarise(results: list[CaseResult]) -> dict[str, str]:
    """Always show counts next to percentages, because the case set is small."""
    checked = [r for r in results if r.retrieval_hit is not None]
    ran = [r for r in results if r.outcome != "not run"]
    faults = [r for r in ran if r.kind == "fault"]
    tricks = [r for r in ran if r.kind == "trick"]
    kept = sum(r.evidence_kept for r in ran)
    latencies = [r.latency_seconds for r in ran if r.latency_seconds is not None]
    costs = [r.cost_usd for r in ran if r.cost_usd is not None]
    return {
        "hit rate (top 3)": rate(sum(bool(r.retrieval_hit) for r in checked), len(checked)),
        "diagnosis accuracy": rate(sum(r.outcome == "correct" for r in faults), len(faults)),
        "quotes found in source": rate(kept, kept + sum(r.evidence_rejected for r in ran)),
        "wrong on trick cases": rate(sum(r.outcome == "wrong" for r in tricks), len(tricks)),
        "errors": rate(sum(r.outcome == "error" for r in ran), len(ran)),
        "median latency": f"{statistics.median(latencies):.1f}s" if latencies else "-",
        "mean cost": f"${statistics.mean(costs):.4f}" if costs else "-",
    }


def save(results: list[CaseResult], summary: dict[str, str], mode: str, model: str,
         note: str) -> Path:
    """Keep every run: full details as JSON, plus one row in results.md."""
    now = datetime.now(UTC)
    folder = FOLDER / "runs"
    folder.mkdir(exist_ok=True)
    path = folder / f"{now:%Y%m%d-%H%M%S}-{mode}.json"
    details = {"time": now.isoformat(timespec="seconds"), "mode": mode, "model": model,
               "note": note, "summary": summary, "cases": [asdict(r) for r in results]}
    path.write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8", newline="\n")
    table = FOLDER / "results.md"
    if not table.exists():
        columns = ["date", "change", "mode", "model", *summary, "details"]
        table.write_text(
            "# Evaluation results\n\nOne row per run, including runs that got worse.\n\n"
            f"| {' | '.join(columns)} |\n|{'---|' * len(columns)}\n",
            encoding="utf-8", newline="\n",
        )
    row = [f"{now:%Y-%m-%d}", note.replace("|", "/"), mode, model, *summary.values(),
           f"[run](runs/{path.name})"]
    with table.open("a", encoding="utf-8", newline="\n") as file:
        file.write(f"| {' | '.join(row)} |\n")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--note", required=True, help="what changed since the last run")
    parser.add_argument("--retrieval-only", action="store_true")
    args = parser.parse_args()

    cases = load_cases(FOLDER / "cases")
    if not cases:
        raise SystemExit("No cases yet. Copy evals/cases/_template.toml to write one.")
    settings = load_settings()
    results: list[CaseResult] = []
    with connect(settings.database_url) as conn:
        for case in cases:
            context = remove_startup_warnings(load_context(case, FOLDER / "contexts"))
            found = retrieve(conn, build_query(case.alert, context), args.mode)
            result = CaseResult(case.id, case.kind, [r.doc_id for r in found[:TOP_K]])
            if case.expected_document:
                result.retrieval_hit = case.expected_document in result.top_documents
            results.append(result)
            if not args.retrieval_only:
                try:
                    record_answer(result, case, diagnose(case.alert, context, found,
                                                         settings.model))
                except AssistantError as error:
                    result.outcome, result.error = "error", str(error)
            print(f"{case.id}: hit={result.retrieval_hit} outcome={result.outcome}")
    summary = summarise(results)
    path = save(results, summary, args.mode,
                "-" if args.retrieval_only else settings.model, args.note)
    for name, value in summary.items():
        print(f"{name:24} {value}")
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
