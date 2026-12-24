---
service: any
fault_type: out-of-memory
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Container killed for using too much memory

## Symptoms

- The pod restarts again and again and may show `CrashLoopBackOff`.
- The last state of the container is `OOMKilled`, usually with exit code 137.
- The application log stops suddenly, with no error or stack trace. If the
  container dies while starting, the log can be empty.

## Likely cause

The container used more memory than its limit, so the Linux kernel stopped it.
Either the limit is too low for normal use, or the application uses more memory
than it should, for example because of a leak or an unusually large request.

If it dies within seconds of starting, suspect the limit. If memory climbs over
hours or days first, suspect a leak.

## Checks

These commands only read.

- `kubectl -n shoplite describe pod <pod>`: look at Last State and at the memory limit.
- `kubectl -n shoplite rollout history deployment/<name> --revision=<number>`: did a recent release change the limit?
- Compare the limit with what the service normally uses.

## Fix

1. If a recent change lowered the limit, restore the earlier value (needs care: restarts the pod).
2. If normal use has grown, raise the limit and the request together.
3. If memory keeps climbing, treat a higher limit as temporary and look for the leak.

It worked if the restart count stops rising and the pod stays ready.
