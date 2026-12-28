---
title: "The first version"
status: "closed"
held: "2026-12-26"
downstream:
  - activities/build-v0-1.md
  - decisions/purpose.md
  - decisions/deployed-like-a-framework.md
  - decisions/one-application.md
  - decisions/llms-grok-through-the-control-plane.md
created: "2026-12-26T15:26:24"
modified: "2026-12-26T15:26:24"
---

## Discussed

- An earlier project's control plane was written up as a template, and the founder found it was not the method he wanted.
- The method: the architecture end state defines every component, each has a status, and a query returns any state. Every row in every table has the same status, upstream and downstream.
- Upstream gates closing and not starting. It replaces the parent field.
- The decisions are the rules, and a new project starts with the generic ones already written. AGENTS.md stays a pointer.
- It works best in one repository.
- It is a framework a project installs, and the harness is the only application.
- The main driver is that an LLM understands the project through the control plane. The tables and the commands exist for that.
- Version 0.1 was built, with this repository described by its own rows.
- A reviewer agent used it as a first-time session twice. Round one found 20 defects and round two 12, among them an activity and its part that could only close in one edit, three ways past the commit gate, and commands that reached files outside the tables. All were fixed.

## Open questions

- Five rules were assumed while building and are not the founder's yet. See `activities/settle-open-rules.md`.
- An agent can still edit a row out of proposed by hand, and `git commit --no-verify` skips both hooks. Both have a proposed activity.
- The package is not published, so a project installs it from this folder.
