---
title: "Status history"
status: "closed"
upstream:
  - activities/state-at-any-date.md
downstream:
  - components/framework.md
kind: "process"
proof: "uv run pytest -q tests/test_history.py"
reads:
  - components/project-db.md
created: "2026-12-26T15:26:24"
modified: "2026-12-28T20:14:17"
---

## Purpose

Keeps when each row changed status, so a query returns the state at any date.
