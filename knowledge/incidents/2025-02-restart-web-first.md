---
service: web
fault_type: outdated-advice
date: 2025-02-10
source: Simulated ShopLite incident
---
# Incident: checkout errors, fixed by restarting web

## What happened

Checkout failed with 502 errors.

## Cause

At that time web kept a pool of open connections to payments, and the pool broke
when payments was released.

## What fixed it

Restart web after every payments release.

## Note

Written for the old version of web. The current version opens a new connection for
each payment, so this advice may no longer apply.
