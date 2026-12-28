# romyko - agent guide

A framework a project installs to get a control plane: the project's record of itself, kept so that an LLM can understand the project and a person can let it work.

`db/` is the control plane and the only record. **The decisions are the rules**, and this guide holds none of its own.

1. Run `romyko status`. It lists what needs the founder, what is active and open, and the decisions in force.
2. Run `romyko rules`. It prints every decision in `db/decisions/` that is in force. Read them before you touch anything.
3. Run `romyko brief <table/row>` on the row you are about to work on.
4. Read `db/minutes/` as needed, for what was said and what is still open.

| Table | Holds |
|---|---|
| `components` | the end state: every part of the finished system, with a status |
| `goals` | what we want |
| `activities` | the work that gets us there |
| `decisions` | what we settled, and why. These are the rules |
| `minutes` | what was said in a session, and what came out of it |

`db/_mdql.md` says which way a link points, and each table's `_mdql.md` says what its rows hold.

| Command | Use |
|---|---|
| `romyko status` | start here. `--json` for the same as data |
| `romyko new <table> <name> "<title>"` | a new row, proposed, stamped, with every required part in place |
| `romyko set <table/row> field=value` | change a field, such as `status=active`. Closing is refused while something upstream is open |
| `romyko link <upstream> <downstream>` | join two rows on both sides. `romyko unlink` undoes it |
| `romyko rename <table/row> <name>`, `romyko remove <table/row>` | change or drop a row and every reference to it |
| `romyko diagram` | redraw the diagram after changing a component |
| `romyko state`, `romyko measure` | what was closed on a day, and throughput against stability, read from git |
| `romyko check`, `romyko prove` | what the commit gate runs: the rows, then the proof of every closed part |
| `romyko query "<sql>"` | any other question about the rows |

`romyko` is the command, and `rom` is a short alias for it. If neither is on PATH, install the romyko package as
a tool. `mdql` queries the rows directly and browses them in a client; it is `brew install mdql-db/tap/mdql`.
