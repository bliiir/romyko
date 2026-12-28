---
title: "One repository, with the database in it"
status: "closed"
decided: "2026-12-26"
downstream:
  - components/framework.md
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:26:24"
---

## Decision

One repository holds the whole system, and the database lives in it.

## Why

The commit gate and the proofs only reach what is in the repository they run in.
