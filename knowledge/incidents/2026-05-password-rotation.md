---
service: payments
fault_type: database-authentication
date: 2026-05-20
source: Simulated ShopLite incident
---
# Incident: payments rejected by the database after a password rotation

## What happened

Every payment returned 503 while all pods were ready. The payments log showed
`password authentication failed for user "shoplite"`.

## Cause

The secret was changed, but the password inside the database was not. Nothing
failed until payments restarted two days later and read the new secret.

## What fixed it

We set the database password to match the secret.

## Lesson

An error can appear long after the change that caused it. Rotate both sides together.
