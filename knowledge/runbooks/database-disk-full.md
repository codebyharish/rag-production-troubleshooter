---
service: db
fault_type: database-disk-full
date: 2026-12-25
source: Project runbook, draft waiting for review
---
# Database volume is full

## Symptoms

- Writes fail, while some reads may still work.
- The database log says `No space left on device`.
- PostgreSQL may stop and then fail to start again, because recovery also needs space.
- Other services report that the database is unavailable, which hides the real cause.

## Likely cause

There is no free space on the volume that holds the database. Common reasons are
growing tables, write-ahead log files that are being kept, or files that do not
belong there, such as an old backup.

PostgreSQL reserves some space in advance, so the first failed write can come
some time after the disk filled up.

## Checks

These commands only read.

- `kubectl -n shoplite logs deployment/db --previous`: look for the message about space.
- `kubectl -n shoplite exec deployment/db -- df -h /var/lib/postgresql/data`: how full is it?
- `kubectl -n shoplite exec deployment/db -- sh -c "du -sh /var/lib/postgresql/data/*"`: what uses the space?

## Fix

1. Make the volume larger, or remove files that clearly do not belong to PostgreSQL (needs care).
2. Never delete anything in `pg_wal` by hand. That can destroy the database.
3. Afterwards, add an alert for 80 percent full.
