---
title: "Commit gate"
status: "closed"
upstream:
  - activities/amend-the-first-commit.md
  - activities/build-v0-1.md
  - activities/proofs-run-at-once.md
  - decisions/all-work-is-an-activity.md
  - decisions/commits-name-the-activity.md
downstream:
  - components/framework.md
  - goals/safe-with-llms.md
kind: "process"
technology: "Git hook"
proof: "uv run pytest -q tests/test_hooks.py"
calls:
  - components/cli.md
created: "2026-12-26T15:26:24"
modified: "2026-12-28T21:02:02"
---

## Purpose

Refuses a commit that fails the checks or names no agreed activity.
