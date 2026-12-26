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

## 2026-12-26: Remove start-up readiness warnings in code

- **Chose:** drop a readiness warning if it was last seen within 30 seconds of the pod
  starting and the pod is not unready now.
- **Considered:** only telling the model to ignore them. I tried that first, and it still
  used them as evidence in all 8 of the wrong trick cases where they were visible.
- **Why:** the model does not reliably follow the instruction, but code always does.
  Known cost: in fault 7 (CPU throttling) it also hides warnings that were a real clue.

## 2026-12-26: Aim for 15 faults before 30

- **Chose:** finish the whole project with 15 faults, then grow towards 30 if there is time.
- **Considered:** going straight to 30.
- **Why:** a complete, measured project is worth more than a larger unfinished one. The 5
  new faults also test the assistant on cases that did not influence the prompt.

## 2026-12-26: The model lists evidence before it decides

- **Chose:** put the evidence first in the answer format, make the model mark each line as
  "problem" or "normal", and let code change the answer to "unclear" if no live line
  shows a problem.
- **Considered:** more prompt text asking the model to abstain, which had not worked.
- **Why:** the model named a cause in 8 of 10 trick cases, often quoting lines that show
  a healthy pod. It writes in the order of the format, so before this change it gave
  its verdict before it had looked at any evidence.

## 2026-12-26: Missing information comes after the verdict

- **Chose:** move `missing_information` behind the verdict in the answer format.
- **Considered:** going back to the verdict first; letting code alone decide.
- **Why:** with it in front of the verdict, no trick case fooled the model (0 of 10), but it
  also said "unclear" for 12 of 15 real faults, often next to a correct cause. It had listed
  something as missing in all 25 cases. The order of the fields changes the answer.

## 2026-12-26: Hybrid search once incidents and postmortems are added

- **Chose:** hybrid search as the default.
- **Considered:** vector search, and hybrid search with reranking.
- **Why:** with runbooks only, vector and hybrid both had the right runbook in the top 3 for
  12 of 15 faults. After adding 5 incidents and 3 postmortems, vector dropped to 8, reranking
  to 9, and hybrid only to 11. The model reads the top 5, where hybrid had it for all 15.
  The measure only counts runbooks, so a helpful past incident still counts as a miss.

## 2026-12-26: Keep the cautious version as the current one

- **Chose:** the version from run 7: 9 of 15 causes, fooled by 0 of 10 trick cases.
- **Considered:** run 4, with 14 of 15 causes but fooled by 8 of 10; run 6, with 11 and 2.
- **Why:** run 4 made 9 confident mistakes in 25 cases and run 7 made 3. A confident wrong
  answer sends the engineer the wrong way, while "unclear" only costs time. Run 6 is close,
  but run 7 is the full system with incidents and postmortems.

## 2026-12-26: Stop at 15 faults

- **Chose:** make 15 faults the final goal.
- **Considered:** growing to 30, the first plan.
- **Why:** more faults would add size, but the known failures need better evidence and
  better checks. Fifteen faults are also few enough to explain each one.

## 2026-12-26: One plain HTML page

- **Chose:** a single HTML file, served by the existing API.
- **Considered:** Streamlit or React, and only the automatic API page.
- **Why:** it needs no new library or service, and answers are easier to read than JSON. It
  also shows how the answer was reached, so a reader can check it. Logs and model answers
  are added as text, never as HTML, so they cannot run code in the page.
