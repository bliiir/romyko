---
title: "Measure"
status: "closed"
upstream:
  - activities/measure-the-method.md
  - decisions/the-method-is-measured.md
downstream:
  - components/framework.md
  - goals/productive-with-llms.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_measure.py"
reads:
  - components/history.md
created: "2026-12-28T20:11:32"
modified: "2026-12-28T20:14:17"
---

## Purpose

Pairs throughput with stability over the row history, so the framework's own claim can be shown wrong.
