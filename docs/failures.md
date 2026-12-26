# What works, what fails, and why

Every number comes from a run in [evals/results.md](../evals/results.md). The full
answers are in `evals/runs`. ShopLite is simulated, and each setup was run only once
per case set, so a difference of one or two cases can be chance.

## Scores

All runs used `qwen3:4b` on a laptop with a 4 GB graphics card, at no API cost.

| Run | Change | Correct cause | Fooled by trick cases | Confident mistakes |
|---|---|---|---|---|
| 1 | Baseline | 3/10 | 8/10 | 13 of 20 |
| 2 | Clearer prompt, shorter answers | 7/10 | 9/10 | 12 of 20 |
| 3 | Code removes start-up warnings | 7/10 | 9/10 | 12 of 20 |
| 4 | 5 new faults and runbooks | 14/15 | 8/10 | 9 of 25 |
| 5 | Evidence before the verdict | 2/15 | 0/10 | 1 of 25 |
| 6 | Missing information after the verdict | 11/15 | 2/10 | 3 of 25 |
| 7 | Incidents, postmortems and hybrid search | 9/15 | 0/10 | 3 of 25 |

A confident mistake is a wrong cause for a real fault, or any cause for a trick case.
Run 7 is the current version. Run 6 found more causes, with fewer documents.

Runs 2 to 6 were designed after reading earlier mistakes on the same cases, so those
scores are partly fitted to them. The first look at faults 11 to 15, in run 4, is the
fairest single result: 5 of 5.

## Result for each fault

| # | Correct cause | Run 1 | Run 4 | Run 7 (current) | Right runbook in top 3, run 7 |
|---|---|---|---|---|---|
| 1 | Container exceeds its memory limit | wrong | correct | wrong | yes |
| 2 | Missing configuration | correct | correct | correct | yes |
| 3 | Image pull failure | correct | correct | correct | yes |
| 4 | Dependency down | error | wrong | wrong | yes |
| 5 | Authentication failure | error | correct | correct | yes |
| 6 | Pod never becomes ready | wrong | correct | correct | yes |
| 7 | Slow responses from throttling | wrong | correct | wrong | no |
| 8 | Traffic cannot reach pods | wrong | correct | unclear | no |
| 9 | Database cannot write | correct | correct | correct | no |
| 10 | Regression after recent deploy | wrong | correct | unclear | yes |
| 11 | Web is configured with a payments address that does not exist, so the name cannot be resolved. | - | correct | correct | no |
| 12 | The liveness probe checks a path that the application does not serve, so Kubernetes keeps restarting a healthy container. | - | correct | unclear | yes |
| 13 | The payments pod requests more memory than the node has, so it cannot be scheduled. | - | correct | correct | yes |
| 14 | The orders table that payments writes to does not exist in the database. | - | correct | correct | yes |
| 15 | The payments pod refers to a secret that does not exist, so its container cannot be created. | - | correct | correct | yes |

"Unclear" means the assistant did not commit to a cause. "Error" means it gave no usable
answer. Faults 11 to 15 did not exist in run 1.

## Main lessons

1. **Telling the model was not enough.** It was told to ignore start-up warnings and still
   used them as evidence. Removing them in code worked, but it then blamed something else.
2. **The order of the answer fields changed the decision.** Asking for evidence first made
   the model abstain. Asking for missing information before the verdict made it abstain
   almost always.
3. **More documents made search harder.** Adding 8 documents cut vector search from 12 to 8
   of 15. Hybrid search dropped only to 11.

## The five worst failures in the current version

1. **Database scaled to zero (fault 4).** The answer blames a password rotation. That comes
   from a past incident in the knowledge base, not from the logs, which say `connection
   refused`. All its quotes are real, so the citation check passes. Checking that a quote
   exists does not check that it supports the claim.
2. **CPU throttling (fault 7).** Search misses the right runbook in every mode. The context has
   no response times or throttling numbers, only a low CPU limit. The start-up filter also
   removes warnings that were a clue here.
3. **Wrong service port (fault 8).** The answer blames the database. The web log says only
   `Connection refused` and not which address was called, so the log itself needs fixing.
4. **Bad release (fault 10).** The model finds the faulty attribute, but all four quotes fail the
   citation check, so code changes the answer to "unclear". Safe, but not helpful.
5. **Right words, wrong reason (faults 11 and 13).** Both are scored correct. One names the
   database instead of payments, and the other calls the memory limit too low when the
   request is too high. Key-term scoring cannot see this.

The scoring also errs the other way: fault 1 is marked wrong because the cause says
"insufficient memory allocation" and never mentions the limit.

By reading the answers, 7 of the 15 causes in run 7 are clearly right.

## Other limits

- **Speed:** a typical answer takes 108 seconds. The goal was under a minute.
- **Citations:** 76 of 92 quotes exist in their source. Whether they support the claim was
  not scored.
- **Confidence is not useful:** wrong answers usually say "high" too.

## What I would try next

- Log the address in failed calls, and collect CPU throttling numbers.
- Label past incidents as history in the prompt, so they are not mistaken for live evidence.
- Compare a larger model on the same cases.
- Repeat each run several times to measure how much scores vary.
