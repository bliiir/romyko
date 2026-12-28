---
title: "Diagram"
status: "closed"
upstream:
  - activities/build-v0-1.md
  - activities/one-diagram.md
  - decisions/a-group-waits-for-its-parts.md
  - decisions/acting-links-stay-separate.md
  - decisions/end-state-is-components.md
  - decisions/no-static-docs.md
  - decisions/one-diagram-every-part.md
downstream:
  - components/framework.md
kind: "process"
technology: "Python, Mermaid"
proof: "uv run pytest -q tests/test_diagram.py"
created: "2026-12-26T15:26:24"
modified: "2026-12-28T21:11:17"
---

## Purpose

Draws every part of the end state from the component rows, each coloured by its status.
