---
service: payments
fault_type: service-port-mismatch
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Service sends traffic to the wrong port

## Symptoms

- Callers get `connection refused` straight away.
- The pods behind the Service are running and ready, with no errors.
- The logs of the target service show no incoming requests at all.
- There may be no new release, because a Service can change without one.

## Likely cause

The Service forwards traffic to a `targetPort` on which the container is not
listening. The pods look healthy because Kubernetes probes them directly and
does not go through the Service.

Healthy pods that receive no requests are the main clue. If the pods are not
ready, look at the readiness probe first.

## Checks

These commands only read.

- `kubectl -n shoplite get service <name> -o yaml`: note the `targetPort`.
- `kubectl -n shoplite get deployment <name> -o yaml`: compare it with the container's port.
- `kubectl -n shoplite describe service <name>`: the Endpoints line should end in the container's port.

## Fix

1. Correct the `targetPort` in the Service manifest and apply it (needs care). No restart is needed.
2. Naming the port in the container and using that name in the Service avoids this mistake.
