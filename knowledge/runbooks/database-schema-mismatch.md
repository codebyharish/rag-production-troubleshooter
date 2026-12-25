---
service: db
fault_type: database-schema-mismatch
date: 2026-12-26
source: Project runbook, draft waiting for review
---
# Database table or column is missing

## Symptoms

- Requests fail while the database and the service are both running and ready.
- Logs show `relation "..." does not exist` or `column "..." does not exist`.
- Connecting and signing in to the database works.

## Likely cause

The database structure does not match what the application expects. A migration
may not have run, may have run against another database, or a table may have
been renamed or dropped.

## Checks

These commands only read.

- `kubectl -n shoplite logs deployment/payments`: which table or column is missing?
- `kubectl -n shoplite logs deployment/db`: does the database report the same error?
- List the tables with `\dt` in `psql`: is there one with a similar name?

## Fix

1. If the table was renamed, rename it back or release a matching application version (needs care).
2. If a migration was skipped, run it (needs care).
3. If the table was dropped, restore the data from a backup. Do not create an empty table first.
