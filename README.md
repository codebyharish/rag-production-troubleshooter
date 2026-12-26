# RAG Assistant for Troubleshooting Production Failures

An assistant that takes an alert plus live Kubernetes context, searches runbooks
and past incidents, and suggests a likely cause and next steps with a source for
every claim. When the evidence is weak, it answers "unclear" instead of guessing.

> **Note:** ShopLite, the company in this project, is simulated. It is a small
> demo shop that runs on a local Kubernetes cluster, with faults injected on purpose.

## Status

A complete first version with 15 faults. It is scored on 25 cases: the 15 faults, and 10
trick cases where the right answer is "unclear". The model runs locally, with no API cost.

## Results

On the same 20 cases, 10 faults and 10 trick cases:

| | Baseline | Current version |
|---|---|---|
| Correct cause | 3/10 | 5/10 |
| Fooled by a trick case (lower is better) | 8/10 | 0/10 |
| Confident mistakes (lower is better) | 13 of 20 | 3 of 20 |
| Right runbook in the top 3 | 8/10 | 7/10 |
| Typical time per answer | 119 s | 110 s |

On the 5 faults added later, the current version finds 4 of 5 causes, so 9 of 15 in total.
Its biggest gain is knowing when not to answer. It still misses real faults, and the
scoring has limits: read [the result for each fault, and what fails and why](docs/failures.md). Every run, good or bad, is
in [evals/results.md](evals/results.md).

![The page after a real diagnosis of fault 1, out of memory](docs/screenshot.png)

This is ShopLite, the practice shop that gets broken on purpose:

![The ShopLite product page](docs/shoplite.png)

## How it works

```mermaid
flowchart LR
    traffic[Traffic script] --> web
    subgraph kind[Local Kubernetes cluster]
        web --> payments --> db[(ShopLite db)]
    end
    faults[Fault scripts] -. break .-> kind
    alert[Alert] --> api[Assistant]
    kind -- pods, logs, events, deploys<br/>read-only --> api
    docs[Runbooks and incidents] --> index[(PostgreSQL + pgvector)]
    index -- best documents --> api
    api <--> llm[Local LLM in Ollama]
    api --> answer[Cause, evidence, next steps<br/>or unclear]
```

1. The assistant reads pod status, logs, events and deploy history from the cluster.
2. It searches the knowledge base with the alert and the most telling context lines.
3. The model answers in a fixed JSON format and cites a source for each claim.
4. Code checks that every quote really appears in its source. If no valid evidence
   from the live context is left, the answer becomes "unclear".

The assistant only suggests commands. It never runs them.

## Setup

You need Docker, [kind](https://kind.sigs.k8s.io/), kubectl, [Ollama](https://ollama.com/) and Python 3.12. The
first run downloads a few gigabytes of images. Commands are for PowerShell.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
```

### Start everything at once

After the setup, `ollama pull qwen3:4b` and creating `.env` (see "Run the assistant"),
double-click `start.bat`. It starts Docker, Ollama, ShopLite, the document database and the
website, waits until each is ready, and opens the website. ShopLite always starts healthy.

The next two sections do the same by hand.

### Run ShopLite and break it

```powershell
python -m shoplite.cluster up          # shop at http://localhost:8080
python -m shoplite.traffic --seconds 30
python -m faults list
python -m faults inject 1
python -m shoplite.cluster status
python -m faults reset
```

### Run the assistant

With a 4 GB graphics card and 16 GB of memory, Ollama needed two settings here. Set them as
environment variables and restart Ollama: `OLLAMA_FLASH_ATTENTION=0` (it crashed without
it) and `LLAMA_ARG_CACHE_RAM=0` (stops it from keeping old prompts in memory).

Copy `.env.example` to `.env`, then set a database password. The model runs on your
own PC, so there is no API key and no fee.

```powershell
ollama pull qwen3:4b
docker compose up -d --wait
python -m app.store                    # index the documents in knowledge/
uvicorn app.main:app --port 8001
```

Open http://localhost:8001, type an alert and choose **Find the cause**. An answer often takes about
2 minutes. The raw API is at http://localhost:8001/docs.

To run the API in Docker with a cluster account that Kubernetes itself limits to
reading:

```powershell
python -m app.reader_access
docker compose --profile api up -d --build --wait
```

## Evaluation

The cases and ground truth are in `evals/cases`. They follow the fault catalogue and
are committed before the assistant is scored on them. Cluster state is recorded
once per fault, so runs are repeatable.

```powershell
python -m evals.capture 1 2 3
python -m evals.run --mode vector --retrieval-only --note "baseline"
python -m evals.run --mode hybrid --note "what changed"
```

A full run takes the local model a long time. If it is interrupted, repeat the same
command with `--resume` to continue where it stopped.

| Metric | How it is measured |
|---|---|
| Retrieval hit rate | The expected document is in the top 3 |
| Diagnosis accuracy | The cause contains the key terms from the ground truth |
| Quotes found in source | Share of quotes that exist in the source they cite |
| Wrong on trick cases | Gave a diagnosis when "unclear" was right |
| Latency and cost | Recorded for every model call. Cost is the API fee, so $0 for a local model |

Two limits to know about: key-term matching can misjudge an answer that is worded
differently, and a quote that exists may still not support the claim. Both need a
review by hand, so each run saves its full answers in `evals/runs`.

## Project layout

| Folder | Content |
|---|---|
| `shoplite/` | Demo shop, Kubernetes manifests, cluster and traffic scripts |
| `faults/` | Injects each fault and resets the shop |
| `app/` | The assistant: context, search, model call, API |
| `knowledge/` | Runbooks, past incidents, postmortem summaries |
| `evals/` | Recorded cluster state, cases, scoring script, results |
| `tests/` | Unit tests |
