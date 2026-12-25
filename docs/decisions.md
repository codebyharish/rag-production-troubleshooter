# Decision log

Each entry: what I chose, what I considered, and why.

## 2026-12-25: Feature branches and pull requests, no `develop` branch

- **Chose:** a working `main`, with one short-lived branch and pull request per feature.
- **Considered:** committing straight to `main`; a long-lived `develop` branch.
- **Why:** pull requests keep each change small and reviewable. A `develop` branch
  adds extra merging with little benefit for one developer.

## 2026-12-25: Python 3.12

- **Chose:** Python 3.12.
- **Considered:** Python 3.14, which is also installed on my machine.
- **Why:** some libraries can be slower to support the newest Python version.
  3.12 meets the project's 3.11+ rule with less risk.

## 2026-12-25: A failed release replaces the old pod (`Recreate`)

- **Chose:** stop the old pod before starting the new one, with one replica each.
- **Considered:** the Kubernetes default, a rolling update.
- **Why:** a rolling update keeps the old pod serving when the new one is broken, which
  is right for production but would hide most of the injected faults here.

## 2026-12-25: Memory-backed 256 MB volume for the ShopLite database

- **Chose:** an `emptyDir` in memory with a size limit.
- **Considered:** a normal persistent volume.
- **Why:** kind's default storage does not enforce sizes, so the "disk full" fault could
  have filled the real disk. The cost is that orders are lost when the pod is deleted.

## 2026-12-25: Turn off Kubernetes service links

- **Chose:** `enableServiceLinks: false`.
- **Considered:** renaming the app's own `DB_PORT` setting.
- **Why:** Kubernetes adds `DB_PORT=tcp://...` for a service called `db`. It replaced the
  app's default port and broke every payment, with a misleading "failed to resolve host" error.

## 2026-12-25: Local models for embeddings and reranking

- **Chose:** `bge-small-en-v1.5` and `ms-marco-MiniLM-L-6-v2`, run with `fastembed`.
- **Considered:** a hosted embedding API; `sentence-transformers`.
- **Why:** free, no key, and repeatable. `fastembed` avoids installing PyTorch, which is
  much larger. A hosted model may search better, which the evaluation can test.

## 2026-12-25: One chunk per runbook section

- **Chose:** split on `## ` headings, at most about 1500 characters, title repeated in each chunk.
- **Considered:** fixed-size chunks with overlap.
- **Why:** runbook sections are already short and complete ideas. Results are then limited
  to the best chunk per document, so "top 3" means three different documents.

## 2026-12-25: Reciprocal rank fusion for hybrid search

- **Chose:** combine vector and keyword results by their positions.
- **Considered:** a weighted sum of the two scores.
- **Why:** the scores are on different scales, so a weighted sum needs tuning that a small
  set of cases cannot support.

## 2026-12-25: Code checks the citations, not only the prompt

- **Chose:** remove quotes that are not in the cited source. With no valid live evidence
  left, change the answer to "unclear".
- **Considered:** relying on the prompt alone.
- **Why:** a prompt is a request, code is a guarantee. It only proves that the quote
  exists, not that it supports the claim.

## 2026-12-25: Score against recorded cluster state

- **Chose:** record the cluster once per fault and run evaluations on the recordings.
- **Considered:** injecting faults live during each evaluation.
- **Why:** every run sees the same input, so a score change comes from my change.

## 2026-12-25: A local model in Ollama instead of a hosted API

- **Chose:** `qwen3:4b`, run by Ollama on my PC.
- **Considered:** a hosted API (the original plan); larger local models.
- **Why:** no key, no fee, and cluster logs never leave the PC. A 4B model is the size
  that fits a 4 GB graphics card. The cost is a weaker model, so I expect more wrong
  answers than from a large hosted one. The evaluation has to show how it does.

## 2026-12-26: First prompt change after the baseline

- **Chose:** three changes in one run: explain that start-up readiness warnings are normal,
  ask for the cause as a full sentence, and limit the length of the answer.
- **Considered:** testing each change alone, which is more precise.
- **Why:** 8 of the 13 wrong answers blamed start-up warnings, and 2 answers ran out of time.
  One run takes about an hour, so I tested them together. The score shows whether they
  help together, not which one helped most.
