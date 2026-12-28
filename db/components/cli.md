---
title: "romyko command"
status: "closed"
upstream:
  - activities/build-v0-1.md
  - activities/proofs-run-at-once.md
  - activities/rename-to-romyko.md
downstream:
  - components/framework.md
  - goals/starts-in-one-command.md
kind: "process"
technology: "Python"
proof: "uv run pytest -q tests/test_cli.py"
calls:
  - components/loader.md
  - components/checker.md
  - components/report.md
  - components/diagram.md
  - components/scaffold.md
  - components/link-verb.md
  - components/agreement.md
  - components/claims.md
  - components/history.md
  - components/measure.md
created: "2026-12-26T15:26:24"
modified: "2026-12-28T20:08:11"
---

## Purpose

The one entry point. It starts a control plane, reads it for a session, changes rows safely and runs the gate.
