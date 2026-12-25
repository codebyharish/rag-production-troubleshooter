---
service: db
fault_type: disk-full
date: 2026-08-17
source: Simulated ShopLite incident
---
# Incident: orders not saved because the database volume was full

## What happened

The database restarted repeatedly and logged `No space left on device`. Payments
returned 503, so the first alert was about checkouts and not about the database.

## Cause

A large export file had been left on the database volume.

## What fixed it

We removed the export file and the database started again. We did not touch
PostgreSQL's own files.

## Lesson

Alert on free space, and keep exports off the database volume.
