---
service: any
fault_type: readiness-probe-failure
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Pod runs but never becomes ready

## Symptoms

- The pod is `Running` but shows `0/1` ready, and the restart count does not rise.
- Events repeat that the readiness probe failed.
- The application log shows a normal start.
- Callers cannot connect, because the Service has no ready pod to send traffic to.

## Likely cause

Kubernetes sends traffic only to pods that pass their readiness probe. If the
application started normally, the probe itself may be wrong: a path that does
not exist, the wrong port, or a timeout that is too short.

The probe error helps. A 404 means the application answered but has no such
path. `Connection refused` that continues means the wrong port or an
application that is not listening. A few refusals while starting are normal.

## Checks

These commands only read.

- `kubectl -n shoplite describe pod <pod>`: compare the readiness settings with the error in the events.
- `kubectl -n shoplite logs <pod>`: which path is being requested, and what is the answer?
- `kubectl -n shoplite describe service <service>`: is the Endpoints line empty?

## Fix

1. Correct the probe path or port in the manifest (needs care: restarts the pod).
2. If the application is only slow to start, allow more time instead.
3. Do not remove the probe to make the alert go away.
