# Evaluation results

One row per run, including runs that got worse.

| date | change | mode | model | hit rate (top 3) | diagnosis accuracy | quotes found in source | wrong on trick cases | errors | median latency | mean cost | details |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-24 | baseline: embeddings only | vector | - | 8/10 (80%) | - | - | - | - | - | - | [run](runs/20261224-195631-vector.json) |
| 2026-12-24 | add keyword search | hybrid | - | 7/10 (70%) | - | - | - | - | - | - | [run](runs/20261224-195640-hybrid.json) |
| 2026-12-24 | add reranking | rerank | - | 8/10 (80%) | - | - | - | - | - | - | [run](runs/20261224-195703-rerank.json) |
| 2026-12-25 | first full run: qwen3:4b, embeddings only | vector | qwen3:4b | 8/10 (80%) | 3/10 (30%) | 65/71 (92%) | 8/10 (80%) | 2/20 (10%) | 119.1s | $0.0000 | [run](runs/20261225-192312-vector.json) |
| 2026-12-25 | prompt: explain start-up warnings, full-sentence cause, shorter answers | vector | qwen3:4b | 8/10 (80%) | 7/10 (70%) | 68/75 (91%) | 9/10 (90%) | 0/20 (0%) | 126.7s | $0.0000 | [run](runs/20261225-201852-vector.json) |
| 2026-12-25 | remove start-up readiness warnings in code | vector | qwen3:4b | 8/10 (80%) | 7/10 (70%) | 62/72 (86%) | 9/10 (90%) | 0/20 (0%) | 113.1s | $0.0000 | [run](runs/20261225-210124-vector.json) |
| 2026-12-25 | 15 faults and 15 runbooks | hybrid | - | 12/15 (80%) | - | - | - | - | - | - | [run](runs/20261225-210808-hybrid.json) |
| 2026-12-25 | 15 faults and 15 runbooks | rerank | - | 11/15 (73%) | - | - | - | - | - | - | [run](runs/20261225-210829-rerank.json) |
| 2026-12-25 | 15 faults and 15 runbooks (first look at faults 11-15) | vector | qwen3:4b | 12/15 (80%) | 14/15 (93%) | 75/89 (84%) | 8/10 (80%) | 0/25 (0%) | 108.6s | $0.0000 | [run](runs/20261225-215832-vector.json) |
| 2026-12-25 | evidence before verdict, each line marked problem or normal | vector | qwen3:4b | 12/15 (80%) | 2/15 (13%) | 77/88 (88%) | 0/10 (0%) | 0/25 (0%) | 103.8s | $0.0000 | [run](runs/20261225-224051-vector.json) |
| 2026-12-25 | missing information after the verdict | vector | qwen3:4b | 12/15 (80%) | 11/15 (73%) | 80/91 (88%) | 2/10 (20%) | 0/25 (0%) | 113.8s | $0.0000 | [run](runs/20261225-232626-vector.json) |
| 2026-12-25 | add 5 incidents and 3 postmortems | vector | - | 8/15 (53%) | - | - | - | - | - | - | [run](runs/20261225-232655-vector.json) |
| 2026-12-25 | add 5 incidents and 3 postmortems | hybrid | - | 11/15 (73%) | - | - | - | - | - | - | [run](runs/20261225-232659-hybrid.json) |
| 2026-12-25 | add 5 incidents and 3 postmortems | rerank | - | 9/15 (60%) | - | - | - | - | - | - | [run](runs/20261225-232721-rerank.json) |
| 2026-12-26 | hybrid search with incidents and postmortems | hybrid | qwen3:4b | 11/15 (73%) | 9/15 (60%) | 76/92 (83%) | 0/10 (0%) | 0/25 (0%) | 107.5s | $0.0000 | [run](runs/20261226-001512-hybrid.json) |
