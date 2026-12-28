---
title: "Rename to romyko"
status: "closed"
downstream:
  - activities/rename-to-romyko.md
held: "2026-12-26"
created: "2026-12-26T16:19:27"
modified: "2026-12-26T16:19:34"
---

## Discussed

- The founder renamed the framework to romyko. The package, the distribution and the repository folder follow the name.
- The command is `romyko`, with `rom` installed as a short alias for the same entry point. The founder asked for `rom` first and then preferred the full name, so both are shipped and the docs use `romyko`.
- "Control plane" stays as the word for what `db/` is. It is what the framework gives a project, not the product's name, so only the rows that name the product changed: the database is `romyko`, the framework component is Romyko, and the CLI component is the romyko command.
- The virtual environment was built under the old path and its shebangs were stale. It was rebuilt.

## Open questions

- Five rules were assumed while building and are not the founder's yet. See `activities/settle-open-rules.md`.
- An agent can still edit a row out of proposed by hand, and `git commit --no-verify` skips both hooks. Both have a proposed activity.
- The package is not published, so a project installs it from this folder.
