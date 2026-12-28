---
title: "Loader"
status: "closed"
upstream:
  - activities/build-v0-1.md
downstream:
  - components/framework.md
  - goals/llms-grok-the-project.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_source.py"
reads:
  - components/project-db.md
  - components/own-db.md
calls:
  - components/mdql.md
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:38:08"
---

## Purpose

Reads every table into rows with one shape, whatever the table is.
