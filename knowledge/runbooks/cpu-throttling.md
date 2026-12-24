---
service: web
fault_type: cpu-throttling
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Service is slow because its CPU limit is too low

## Symptoms

- Responses are slow or time out, but some still succeed.
- Starting up takes much longer than usual.
- Health probes fail now and then with a timeout.
- There is often no error in the application log.

## Likely cause

The container reaches its CPU limit, and Linux makes it wait. Unlike memory, too
much CPU use does not kill a container, it only slows it down. Slow answers to a
liveness probe can then cause restarts that look like crashes.

The limit may be too low, or the service may be doing more work than before.

## Checks

These commands only read.

- `kubectl -n shoplite describe pod <pod>`: how low is the CPU limit? Look for probe timeouts.
- `kubectl -n shoplite rollout history deployment/<name> --revision=<number>`: did the limit change?
- `kubectl -n shoplite exec <pod> -- cat /sys/fs/cgroup/cpu.stat`: `nr_throttled` rises when the container is held back.
- Check that the services it calls are not the slow part.

## Fix

1. Restore or raise the CPU limit (needs care: restarts the pod).
2. If the load has grown, add replicas.
3. If CPU use rose after a release, compare it with the previous version.
