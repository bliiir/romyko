---
title: "Checker"
status: "closed"
upstream:
  - activities/build-v0-1.md
  - activities/refuse-an-unlinked-part.md
  - decisions/a-group-waits-for-its-parts.md
  - decisions/closed-needs-a-proof.md
  - decisions/dropped-not-a-sixth-status.md
  - decisions/links-up-and-down.md
  - decisions/one-status-everywhere.md
downstream:
  - components/framework.md
  - goals/safe-with-llms.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_rules.py"
created: "2026-12-26T15:26:24"
modified: "2026-12-28T21:11:16"
---

## Purpose

Refuses what MDQL cannot: missing references, one-sided links, closing out of order, parts without work or proof.
