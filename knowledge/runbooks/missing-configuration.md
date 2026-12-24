---
service: any
fault_type: missing-configuration
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Service crashes at startup because a setting is missing

## Symptoms

- The pod shows `CrashLoopBackOff` soon after a release or configuration change.
- The container exits with an application error code such as 1, not 137.
- The log ends with an error that names a missing variable, key or file.
- The same few log lines repeat at every restart.

## Likely cause

The application needs a setting that it did not receive. Common reasons are a
variable removed or renamed in the deployment, or a ConfigMap or Secret that
does not contain the expected key.

If Kubernetes cannot find the ConfigMap or Secret at all, the status is
`CreateContainerConfigError` instead, and the application never starts.

## Checks

These commands only read.

- `kubectl -n shoplite logs <pod> --previous`: read the last lines before the crash.
- `kubectl -n shoplite get deployment <name> -o yaml`: compare the `env` section with what the log asks for.
- `kubectl -n shoplite rollout history deployment/<name> --revision=<number>`: find the change.

## Fix

1. Put the missing setting back in the manifest and apply it (needs care: restarts the pod).
2. If a release caused it and the right value is not known, roll back first.

Restarting the pod alone does not help, because the setting is still missing.
