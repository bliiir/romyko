---
title: "Link"
status: "closed"
upstream:
  - activities/a-committed-name-stays.md
  - activities/build-v0-1.md
  - decisions/acting-links-stay-separate.md
  - decisions/links-up-and-down.md
downstream:
  - components/framework.md
  - goals/productive-with-llms.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_links.py"
writes:
  - components/project-db.md
created: "2026-12-26T15:26:24"
modified: "2026-12-28T21:11:17"
---

## Purpose

Joins two rows and writes both sides.
