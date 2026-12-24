# Evaluation results

One row per run, including runs that got worse.

| date | change | mode | model | hit rate (top 3) | diagnosis accuracy | quotes found in source | wrong on trick cases | errors | median latency | mean cost | details |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-24 | baseline: embeddings only | vector | - | 8/10 (80%) | - | - | - | - | - | - | [run](runs/20261224-195631-vector.json) |
| 2026-12-24 | add keyword search | hybrid | - | 7/10 (70%) | - | - | - | - | - | - | [run](runs/20261224-195640-hybrid.json) |
| 2026-12-24 | add reranking | rerank | - | 8/10 (80%) | - | - | - | - | - | - | [run](runs/20261224-195703-rerank.json) |
