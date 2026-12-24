# RAG Assistant for Troubleshooting Production Failures

An assistant that takes an alert plus live Kubernetes context, searches runbooks
and past incidents, and suggests a likely cause and next steps with a source for
every claim. When the evidence is weak, it answers "unclear" instead of guessing.

> **Note:** ShopLite, the company in this project, is simulated. It is a small
> demo shop meant to run on a local Kubernetes cluster, with faults injected on purpose.

## Status

Early development (Week 1). Nothing is runnable yet. The aim of this phase is to
get ShopLite running on kind and inject the first fault.
