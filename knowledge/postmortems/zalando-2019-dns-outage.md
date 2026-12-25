---
service: any
fault_type: out-of-memory
date: 2019-01-07
source: https://github.com/zalando-incubator/kubernetes-on-aws/blob/dev/docs/postmortems/jan-2019-dns-outage.md
---
# Zalando, January 2019: cluster DNS ran out of memory

Short summary. Read the source for the full account.

## What happened

A slow downstream service caused retries, and the extra requests multiplied DNS
lookups. The CoreDNS pods went over their small memory limit, were `OOMKilled`,
and could not recover under the load. No service in the cluster could resolve
names, and shop pages returned errors for over an hour.

## What fixed it

The on-call engineer raised the memory setting of CoreDNS from 100Mi to 2000Mi.

## Lesson

A limit based on normal use can be too small for a spike. Monitoring that depends on
the failed system may stay silent, so some alerts should run outside the cluster.
