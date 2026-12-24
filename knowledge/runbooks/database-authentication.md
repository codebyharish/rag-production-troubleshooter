---
service: payments
fault_type: database-authentication
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Database rejects the password

## Symptoms

- Every request that needs the database fails, straight away rather than after a timeout.
- Logs say that password authentication failed for a user.
- The database pod is running and ready.
- It often starts just after a pod restart or a change to a secret.

## Likely cause

The service and the database do not agree on the password. Usually the secret
was changed but the password inside the database was not, or the other way round.

Pods read a secret into environment variables only when they start. A wrong
secret can therefore go unnoticed until the next restart.

## Checks

These commands only read.

- `kubectl -n shoplite logs deployment/db`: does the database log the same failure?
- `kubectl -n shoplite get secret <name> -o jsonpath='{.metadata.managedFields[*].time}'`: when did it change? This does not print the password.
- `kubectl -n shoplite get pods`: did the service restart after that change?

## Fix

1. Put the correct password in the secret, or change it in the database, so both match (needs care).
2. Restart the service so that it reads the new value (needs care).
3. Never paste a password into chat, tickets or logs.
