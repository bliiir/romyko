# romyko

A framework a project installs to get a control plane: the project's record of itself, kept in the repository as a database of Markdown rows.

## Why

An LLM session starts knowing nothing about the project. Everything it does well depends on how fast it can get a correct picture: what the system is meant to be, what exists, what was settled, what to do next. The control plane exists to give it that picture. The tables, the `romyko` command and MDQL are all means to that end.

- There is one application now, the harness. The founder asks it, and it queries, presents and manages the work. So nothing here has a screen of its own. Every command prints plain text an LLM can read in one pass, or JSON the harness can draw however the founder asked.
- The founder holds no state between sessions and cannot read everything an agent does. `romyko status` puts what needs a person in one list. The checker and the commit gate hold the rest.
- Prose rules get forgotten by the next session. Here a rule is a row: a query returns it, the status report lists it under the part it is about, and `romyko brief` prints it in full beside the work it binds.

## The method

1. The architecture end state defines every component of the system, one row each.
2. Every row in every table has the same `status`, `upstream` and `downstream`.
3. Status is `proposed`, `open`, `active`, `blocked` or `closed`. A row closed without being finished says why under `Dropped`.
4. A reference is `table/row.md` and may point into any table. Every link is written on both sides.
5. Upstream has to be closed before this row can be closed. It does not have to be closed before this row is started.
6. Any state of the system is a query: the end state is every component, the current state is the closed ones.
7. The decisions are the rules. A new project starts with the generic ones already written, and `AGENTS.md` only points at them.

An activity is upstream of the component it delivers. A part is upstream of the group it belongs to. A component is upstream of the goal that needs it. A decision is upstream of the rows it is about.

## Start

Install MDQL first. It comes two ways, and a project wants both:

```sh
brew install mdql-db/tap/mdql   # or: cargo install mdql
```

That is the full CLI: the REPL, the browser client, create, inspect, stamp, rename and sync. The
Python wheel, which carries the library romyko reads the rows with and an `mdql` command limited to
`validate`, `query` and `schema`, arrives as a dependency of romyko. `romyko query` uses the wheel's
command, so romyko works without the full CLI; `mdql client db` and the REPL do not.

The package is not published yet, so install it from a clone:

```sh
uv tool install --editable ~/repos/romyko
cd my-project && git init
romyko init my-project
romyko status
```

`romyko init` writes `db/` with five tables, 19 starting decisions, placeholder components, goals and activities, the first diagram, `AGENTS.md` with `CLAUDE.md` linked to it, and two git hooks. The first open activity is the founder's: describe the real end state and replace the placeholders.

A repository that already has an `AGENTS.md` or `CLAUDE.md` keeps it and gets the control plane added at the end. A repository that already has a `pre-commit` hook, or takes its hooks from somewhere else, is refused with the reason.

It works best in one repository. The commit gate and the proofs only reach what is in the repository they run in.

## Commands

Every command works from any folder inside the repository. `rom` is a short alias for `romyko` and takes the same commands.

| Command | Use |
|---|---|
| `romyko status` | what needs the founder, what an agent can start, what can be closed, goals not met, parts not built, the decisions in force, the last session's open questions. `--json` for the same as data |
| `romyko rules` | every decision in force, in full. The whole rule book in one read |
| `romyko brief <table/row>` | one row with everything upstream and downstream of it, and the decisions that apply, in full |
| `romyko new <table> <name> "<title>"` | a new row: proposed, stamped from the clock, every required field and section in place. `field=value` sets a field. New minutes are closed and start with the questions the last session left open |
| `romyko set <table/row> field=value` | change a field, checked against the schema. `status=closed` is refused while something upstream is open |
| `romyko link <upstream> <downstream>` | join two rows, both sides written, refused if it would close a circle. `romyko unlink` undoes it |
| `romyko rename <table/row> <name>` | rename a row, and every reference follows. An activity a commit names keeps its name, whatever its status |
| `romyko remove <table/row>` | delete a row and every reference to it. A closed row, or an activity a commit names, is never removed |
| `romyko diagram` | redraw `diagrams/architecture.md`: every part of the end state as Mermaid, coloured by status |
| `romyko state [--on <date>]` | which parts were closed on a day, replayed from git, because a row's own stamps can be typed by hand |
| `romyko measure` | throughput paired with stability over the row history: parts closed a week, lead time, parts and decisions undone within a month, each with its sample and interval |
| `romyko check` | schemas, references, mirrored links, cycles, closing order, coverage, proofs named, nothing left as `romyko new` wrote it, hooks intact, diagram fresh |
| `romyko prove` | run the proof of every closed part, and show the output of one that fails |
| `romyko hooks` | write the two git hooks again |
| `romyko query "<sql>"` | anything else, answered by MDQL. Views: `end_state`, `current_state`, `open_work`, `rules_in_force`, `needs_agreement` |

## The order things close in

An activity closes when its work is done. The part it delivers then shows in `romyko status` as having nothing open upstream, and closes once it has a proof that passes. The group closes after its last part, and the goal after everything it needs. Each step is its own edit and each passes the check.

## What is enforced, and by what

| Rule | Mechanism |
|---|---|
| Only known fields, sections and statuses | MDQL schema, `reject_unknown_*` on |
| Every table has a title and the same three fields | checker, including tables a project adds |
| No reference to a missing row, no one-sided or repeated link, no cycle | checker |
| Nothing closes while something upstream is open | checker |
| A part that is open or being built has work the founder agreed to | checker. Proposed work does not count |
| A closed goal has something upstream | checker |
| A closed part has a proof, and the proof passes | checker, then `romyko prove` |
| A commit names an activity that is agreed and not long closed | `commit-msg` hook. The message is read by `romyko`, never by the shell. A closed activity is refused once it closed more than two commits back, so the closing commit can be amended, the first commit of a repository included, and one more commit can still name it. A merge commit needs the line like any other |
| A commit passes the checks, and is the tree that was checked | `pre-commit` hook. A project's own `make check` runs after the control plane's and cannot replace it |
| A clone has its gate from the first `romyko` command run in it | every command switches the hooks on. Before that, nothing does |
| The control plane sits at the top of the repository | `romyko init` refuses anywhere else, and `romyko check` fails if it was moved |
| A command only touches rows | every row is named `table/row` in lower case with hyphens, and anything else is refused |
| The hooks are the framework's | `romyko check` compares them, so an emptied hook fails the next check |

## What is not enforced yet

- An agent can edit a row out of `proposed` by hand. Agreement is a convention until `activities/agreement-by-the-founder` is built.
- `git commit --no-verify` skips both hooks.
- Two sessions can pick up the same activity.
- A closed decision can be edited in place.
- A past state comes from git history only.
- A proof is any command. `true` passes.
- The commit that empties a hook is not stopped by it. The next check is.

Each has a proposed activity in `db/activities/`. Run `uv run romyko status` here to see them.

`romyko link` and `romyko set` rewrite a row's frontmatter in MDQL's field order.

## This repository

It is described by its own rows. `db/` is the framework's control plane, `romyko/` the package, `tests/` the proofs. `make check` is the package's own format, lint, types and tests. `make gate` is everything the commit gate runs: `romyko check`, `romyko prove`, then `make check`.
