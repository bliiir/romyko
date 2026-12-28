---
title: "Catch a commit that skipped the hooks"
status: "proposed"
priority: "P1"
owner: "agent"
downstream:
  - goals/safe-with-llms.md
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:26:24"
---

## Done when

A commit made with `--no-verify`, or one that empties a hook, is caught before it is shared, by a check on the server or a rule in the harness.
