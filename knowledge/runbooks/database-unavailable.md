---
service: db
fault_type: database-unavailable
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Service cannot connect to the database

## Symptoms

- Requests that need the database fail, while the service itself stays ready.
- Logs show `connection refused`, a timeout, or that the server closed the connection.
- The database pod is missing, not ready or restarting.

## Likely cause

The database is not accepting connections. It may be scaled to zero, crashed,
still starting, or blocked by something else. The errors appear in the service
that calls the database, but the fault is in the database.

`Connection refused` means that nothing is listening. If the error is about a
password instead, the database is up and this is a different problem.

## Checks

These commands only read.

- `kubectl -n shoplite get deployment db`: how many replicas are wanted, and how many are ready?
- `kubectl -n shoplite get pods -l app=db`: is there a pod at all?
- `kubectl -n shoplite logs deployment/db`: if a pod exists, why is it not ready?
- `kubectl -n shoplite get events --sort-by=.lastTimestamp`: look for scaling or eviction.

## Fix

1. If it was scaled to zero, find out why, then scale it back to one (needs care).
2. If the pod is crashing, fix the cause shown in its log.
3. Do not restart the calling services first. They recover when the database is back.
