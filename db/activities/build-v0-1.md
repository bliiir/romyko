---
title: "Build version 0.1"
status: "closed"
upstream:
  - minutes/2026-12-26-first-version.md
downstream:
  - components/agent-guide.md
  - components/checker.md
  - components/cli.md
  - components/commit-gate.md
  - components/diagram.md
  - components/link-verb.md
  - components/loader.md
  - components/own-db.md
  - components/readme.md
  - components/report.md
  - components/scaffold.md
priority: "P0"
owner: "agent"
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:28:08"
---

## Done when

`make check` passes, and `romyko init` in an empty repository gives a project that passes too.

## Steps

- [x] One status, upstream and downstream in every schema
- [x] Loader, checker, status, brief, diagram
- [x] `romyko init` with the starting decisions and placeholders
- [x] `romyko link`
- [x] Commit gate
- [x] This repository described with itself
