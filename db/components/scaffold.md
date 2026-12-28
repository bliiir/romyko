---
title: "Scaffold"
status: "closed"
upstream:
  - activities/build-v0-1.md
  - decisions/deployed-like-a-framework.md
  - decisions/times-from-the-clock.md
downstream:
  - components/framework.md
  - goals/starts-in-one-command.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_scaffold.py"
writes:
  - components/project-db.md
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:38:08"
---

## Purpose

Writes a control plane into an empty repository: schemas, starting decisions, placeholders, guide and hooks.
