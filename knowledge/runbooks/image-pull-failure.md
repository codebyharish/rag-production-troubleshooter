---
service: any
fault_type: image-pull-failure
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Kubernetes cannot pull the container image

## Symptoms

- The new pod stays in `ErrImagePull` or `ImagePullBackOff`.
- The restart count stays at 0, because the container has never started.
- There are no application logs for the new pod.
- Events say that the image was not found or that access was denied.

## Likely cause

The image name or tag does not exist, or the cluster is not allowed to download
it. A typing mistake in the tag and a release that ran before its image was
published are the usual reasons. Registries often give the same "denied"
message for a missing image and for missing credentials.

## Checks

These commands only read.

- `kubectl -n shoplite describe pod <pod>`: read the full image name and the error in the events.
- `kubectl -n shoplite rollout history deployment/<name> --revision=<number>`: which image worked before?
- Check in the registry or on the build machine that this exact tag exists.

## Fix

1. Correct the tag, or roll back to the last image that worked (needs care).
2. If the image was never published, build and publish it, then deploy again.
3. If the tag exists, check the registry credentials.
