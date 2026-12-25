---
service: any
fault_type: liveness-probe-failure
date: 2026-12-26
source: Project runbook, draft waiting for review
---
# Healthy container restarted by a failing liveness probe

## Symptoms

- The restart count keeps rising, but the application log shows a normal start and a clean shutdown.
- Events show `Liveness probe failed` and that the container will be restarted.
- There is no crash, stack trace or `OOMKilled`.

## Likely cause

Kubernetes stops the container because its liveness check fails. The check may
use a wrong path or port, or give the application too little time. A 404 from
the check means that the application answers but the path is wrong.

## Checks

These commands only read.

- `kubectl -n shoplite get events --sort-by=.lastTimestamp`: what does the failed check return?
- `kubectl -n shoplite describe pod <pod>`: which path, port and timing does the liveness probe use?
- `kubectl -n shoplite logs <pod> --previous`: did the application stop by itself, or was it told to?

## Fix

1. Point the probe at a path that the application serves (needs care: restarts the pod).
2. If the application starts slowly, allow more time before the first check.
3. It worked if the restart count stops rising.
