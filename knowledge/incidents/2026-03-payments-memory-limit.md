---
service: payments
fault_type: out-of-memory
date: 2026-03-12
source: Simulated ShopLite incident
---
# Incident: payments restarted after its memory limit was lowered

## What happened

Checkouts failed for 25 minutes. The payments pod restarted every minute and its
last state was `OOMKilled`. The application log ended without an error.

## Cause

A cost-saving change had lowered the memory limit of payments below what the
service needs to start.

## What fixed it

We restored the earlier limit. Restarting the pod by hand had not helped.

## Lesson

Compare the limit with real use before lowering it, and look at the last deploy first.
