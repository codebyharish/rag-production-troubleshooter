"""HTTP API for the assistant. Start with: uvicorn app.main:app --port 8001"""

import logging
import time
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.assistant import Answer, AssistantError, diagnose
from app.config import load_settings
from app.context import ContextError, collect_context, remove_startup_warnings
from app.retrieval import build_query, retrieve
from app.store import connect

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("api")

app = FastAPI(title="Troubleshooting assistant")


class AlertRequest(BaseModel):
    alert: str = Field(min_length=3, max_length=2000)
    service: str = Field(pattern=r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(Path(__file__).with_name("page.html"))


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/diagnose")
def diagnose_alert(request: AlertRequest) -> Answer:
    start = time.perf_counter()
    settings = load_settings()
    try:
        context = remove_startup_warnings(collect_context(request.service))
    except ContextError as error:
        # Still answer: with no live evidence the result can only be "unclear".
        log.warning("no live context: %s", error)
        context = {}
    try:
        with connect(settings.database_url) as conn:
            results = retrieve(conn, build_query(request.alert, context), settings.retrieval_mode)
        answer = diagnose(request.alert, context, results, settings.model)
    except psycopg.Error as error:
        log.error("knowledge search failed: %s", error)
        raise HTTPException(503, "knowledge search is not available") from error
    except AssistantError as error:
        log.error("diagnosis failed: %s", error)
        raise HTTPException(502, str(error)) from error
    log.info("diagnosed service=%s verdict=%s total_seconds=%.2f documents=%s",
             request.service, answer.diagnosis.verdict, time.perf_counter() - start,
             ",".join(result.doc_id for result in results))
    return answer
