---
service: any
fault_type: missing-secret
date: 2026-12-26
source: Project runbook, draft waiting for review
---
# Container not created because a secret is missing

## Symptoms

- The pod shows `CreateContainerConfigError` and never starts, so there are no logs.
- Events show `secret "..." not found`, or that a key is missing in a secret.

## Likely cause

The pod refers to a Secret or ConfigMap that does not exist in its namespace.
The name may be misspelled, or a release may use a new secret that nobody
created. This is not a wrong password: the container never ran.

## Checks

These commands only read.

- `kubectl -n shoplite get events --sort-by=.lastTimestamp`: which secret is missing?
- `kubectl -n shoplite get secrets`: which names exist? This does not show the values.
- `kubectl -n shoplite get deployment <name> -o yaml`: which secret does the pod refer to?

## Fix

1. If the name is wrong, correct the reference (needs care: restarts the pod).
2. If the secret should exist, create it from your password store. Never put the value in Git.
3. It worked if the container starts and becomes ready.
