---
service: any
fault_type: pod-not-scheduled
date: 2026-12-26
source: Project runbook, draft waiting for review
---
# Pod stays pending because no node fits

## Symptoms

- The pod stays in `Pending` and has no container status and no logs.
- Events show `FailedScheduling`, often with `Insufficient memory` or `Insufficient cpu`.

## Likely cause

The pod requests more CPU or memory than any node has free. Kubernetes reserves
the requested amount before starting a pod, even if the application would use
less. A typing mistake in the unit, such as `Gi` for `Mi`, is a common reason.

## Checks

These commands only read.

- `kubectl -n shoplite describe pod <pod>`: read the `FailedScheduling` message and the requests.
- `kubectl describe nodes`: how much can be allocated, and how much is reserved?
- `kubectl -n shoplite rollout history deployment/<name> --revision=<number>`: did a release change the request?

## Fix

1. If the request is a mistake, restore the earlier value (needs care).
2. If it is really needed, free resources or add a larger node.
3. It worked if the pod leaves `Pending` and becomes ready.
