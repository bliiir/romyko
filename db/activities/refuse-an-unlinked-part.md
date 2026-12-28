---
title: "Refuse a part that is linked to nothing"
status: "closed"
upstream:
  - minutes/2026-12-28-method-review.md
downstream:
  - components/checker.md
priority: "P1"
owner: "agent"
created: "2026-12-28T20:06:52"
modified: "2026-12-28T20:52:38"
---

## Done when

The checker refuses a part that neither acts on another part nor is acted on by one, and every part in this repository and in what `romyko init` writes says how it connects.
