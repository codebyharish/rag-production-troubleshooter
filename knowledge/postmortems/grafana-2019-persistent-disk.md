---
service: db
fault_type: storage-failure
date: 2020-01-24
source: https://grafana.com/blog/how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons
---
# Grafana Labs, December 2019: cloud disk failure stopped the database

Short summary. Read the source for the full account.

## What happened

The cloud provider's disks became very slow or failed, so the Cassandra database pods
went down. They were set to start one at a time in order, and one pod with a broken
disk blocked all the others.

## Why recovery was slow

The new database pods had new IP addresses, but the services using them did not look
the name up again. Restarting those services took most of the 23 hours.

## Lesson

Clients should resolve a service name again after losing every connection. Check whether
a start order that is safe in normal times can block a recovery.
