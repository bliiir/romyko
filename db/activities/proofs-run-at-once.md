---
title: "Run the proofs at once, and the suite once"
status: "closed"
upstream:
  - minutes/2026-12-28-method-review.md
downstream:
  - components/cli.md
  - components/commit-gate.md
priority: "P1"
owner: "agent"
created: "2026-12-28T20:08:11"
modified: "2026-12-28T20:52:38"
---

## Done when

`romyko prove` runs every proof at the same time and reports each failure with its output, and the commit gate runs this package's tests once rather than twice.
