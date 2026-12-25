---
service: any
fault_type: service-name-resolution
date: 2026-12-26
source: Project runbook, draft waiting for review
---
# Service address cannot be resolved

## Symptoms

- Calls to another service fail with `Temporary failure in name resolution`,
  `Name or service not known` or a similar DNS error.
- Both pods are running and ready.
- The service being called logs no requests at all.

## Likely cause

The caller uses a host name that does not exist. Usually the address in its
configuration is misspelled, or the Service was renamed. If one name fails and
others work, suspect the address. If every name fails, suspect cluster DNS.

## Checks

These commands only read.

- `kubectl -n shoplite logs deployment/<caller>`: which host name fails?
- `kubectl -n shoplite get deployment <caller> -o yaml`: which address is configured?
- `kubectl -n shoplite get services`: does a Service with exactly that name exist?

## Fix

1. Correct the address in the caller's configuration (needs care: restarts the pod).
2. If the Service was renamed, update every caller.
3. Confirm that the called service receives requests again.
