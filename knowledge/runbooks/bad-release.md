---
service: any
fault_type: bad-release
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# New release returns errors

## Symptoms

- Errors with status 500 begin right after a release.
- The pods are running and ready, and they do not restart.
- The log shows the same exception and stack trace for each failed request.
- The services it depends on are healthy.

## Likely cause

The new version contains a bug. Health checks pass because they do not run the
broken code. The strongest evidence is timing: the errors start with the new
version, and the previous version did not have them.

A release at about the same time is not proof. The stack trace should point to
the application's own code, not to a network or database failure.

## Checks

These commands only read.

- `kubectl -n shoplite get replicasets -o wide`: which image is new, and when did it start?
- `kubectl -n shoplite logs deployment/<name>`: which line of the application raised the error?
- Compare when the errors began with when the release happened.

## Fix

1. Roll back: `kubectl -n shoplite rollout undo deployment/<name>` (needs care).
2. Confirm that the errors stop, then fix the bug and add a test for that request.
3. If errors continue after the rollback, the release was not the cause.
