---
title: "Settle the rules that were assumed"
status: "closed"
upstream:
  - minutes/2026-12-28-method-review.md
downstream:
  - goals/llms-grok-the-project.md
priority: "P0"
owner: "founder"
created: "2026-12-26T15:26:24"
modified: "2026-12-28T21:11:51"
---

## Done when

Each of these is a decision row, agreed or changed.

## Steps

- [x] A row closed without being finished is `closed` with a Dropped section, and there is no sixth status: `decisions/dropped-not-a-sixth-status.md`
- [x] A group lists its parts upstream, so the group closes last: `decisions/a-group-waits-for-its-parts.md`
- [x] A decision is upstream of the rows it is about: `decisions/a-decision-is-upstream-of-what-it-binds.md`
- [x] A minute is upstream of the decisions and activities that came out of it: `decisions/a-minute-is-upstream-of-what-came-out-of-it.md`
- [x] `reads`, `writes`, `calls`, `sends` and `runs` stay separate from upstream and downstream: `decisions/acting-links-stay-separate.md`
