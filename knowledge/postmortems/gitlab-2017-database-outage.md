---
service: db
fault_type: data-loss
date: 2017-02-10
source: https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/
---
# GitLab, January 2017: data removed from the primary database

Short summary. Read the source for the full account.

## What happened

Under heavy load, the standby database fell behind and replication stopped. While
trying to rebuild the standby, an engineer deleted the data directory on the
primary by mistake. About 300 GB was gone within seconds.

## Why recovery was hard

The regular dumps had been failing because of a version mismatch, and the emails that
would have reported it were rejected. Changes made over several hours were lost.

## Lesson

Check which host you are on before a destructive command. A backup counts only after
a restore has been tested, and a failing backup job must raise an alert.
