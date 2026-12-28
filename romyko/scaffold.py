"""What `romyko init` writes into a repository: the schemas, the starting decisions, placeholder rows and the hooks."""

from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from mdql import Database

from romyko import links
from romyko.diagram import Mermaid
from romyko.model import STATUSES
from romyko.source import MdqlSource

FIELD = "  {name}:\n    type: {type}\n    required: {required}\n"
SHARED_FIELDS = (
    FIELD.format(name="title", type="string", required="true")
    + FIELD.format(name="status", type="string", required="true")
    + f"    enum: [{', '.join(STATUSES)}]\n"
    + FIELD.format(name="upstream", type="string[]", required="false")
    + FIELD.format(name="downstream", type="string[]", required="false")
    + FIELD.format(name="blocked_by", type="string", required="false")
)
LINKS = "".join(
    FIELD.format(name=n, type="string[]", required="false") for n in ("reads", "writes", "calls", "sends", "runs")
)
KINDS = "actor, external, group, process, table, document"

# table: (own frontmatter, own sections as (name, required), what the table is)
TABLES: dict[str, tuple[str, tuple[tuple[str, bool], ...], str]] = {
    "components": (
        FIELD.format(name="kind", type="string", required="true")
        + f"    enum: [{KINDS}]\n"
        + FIELD.format(name="technology", type="string", required="false")
        + FIELD.format(name="proof", type="string", required="false")
        + LINKS,
        (("Purpose", True), ("Rules", False)),
        "Every part of the system, and every outside party it touches. Together the rows are the end state. The rows that are closed are the current state.\n\nA part lists the group it belongs to in `downstream`. `reads`, `writes`, `calls`, `sends` and `runs` list the components this one acts on.\n\n`proof` is the command that shows a closed part works, run from the root of the repository. Groups, people and outside services need none.",
    ),
    "goals": (
        "",
        (("Outcome", True), ("Measure", True)),
        "What we want. A goal lists the components and activities it needs in `upstream`.",
    ),
    "activities": (
        FIELD.format(name="priority", type="string", required="true")
        + "    enum: [P0, P1, P2, P3]\n"
        + FIELD.format(name="owner", type="string", required="true")
        + "    enum: [founder, agent]\n",
        (("Done when", True), ("Steps", False)),
        "The work. An activity lists what it delivers or serves in `downstream`, and the work that has to finish before it can in `upstream`.\n\n`Dropped` says why an activity was closed without being finished.",
    ),
    "decisions": (
        FIELD.format(name="decided", type="date", required="true"),
        (("Decision", True), ("Why", False)),
        "Every decision about the project. These are the rules. A decision is in force while it is closed and has no `Dropped` section.\n\nA changed decision is a new row with the old one in `upstream`. The old row gets a `Dropped` reason and its text is left alone. Why is left out when no reason was given, and holds who agreed and when they were asked. Decision is one paragraph: `romyko rules` prints the whole rule book one rule to a line.",
    ),
    "minutes": (
        FIELD.format(name="held", type="date", required="true"),
        (("Discussed", True), ("Open questions", False)),
        "What was said in a session. A minute lists the decisions and activities that came out of it in `downstream`.\n\n`Open questions` holds everything still open, carried over from the session before, so the latest minute is the whole list.",
    ),
}

VIEWS = {
    "end_state": "SELECT path, kind, status, title FROM components WHERE Dropped IS NULL ORDER BY path",
    "current_state": "SELECT path, kind, title FROM components WHERE status = 'closed' AND Dropped IS NULL ORDER BY path",
    "open_work": "SELECT path, priority, status, owner, title FROM activities WHERE status != 'closed' ORDER BY priority",
    "rules_in_force": "SELECT path, title FROM decisions WHERE status = 'closed' AND Dropped IS NULL ORDER BY path",
    "needs_agreement": "SELECT path, title FROM decisions WHERE status = 'proposed' ORDER BY path",
}

# name: (title, decision, why)
DECISIONS: dict[str, tuple[str, str, str]] = {
    "llms-grok-through-the-control-plane": (
        "The control plane is how an LLM understands the project",
        "The main driver is to enable the LLMs to grok the project through the control plane. Tooling like CLIs (ie mdql) and the control plane parts (minutes, decisions, architecture, components, goals, activities) are enablers for that.",
        "",
    ),
    "one-application": (
        "There is one application, the harness",
        "There is only one application now: the harness. All queries, presentations and task management go through it.",
        "",
    ),
    "one-repository": (
        "One repository, with the database in it",
        "One repository holds the whole system, and the database lives in it.",
        "The commit gate and the proofs only reach what is in the repository they run in.",
    ),
    "decisions-are-the-rules": (
        "The decisions are the rules",
        "The decisions are the rules. AGENTS.md holds none of its own: it says what the project is, where the rows are, and to read the decisions, then the minutes as needed.",
        "",
    ),
    "end-state-is-components": (
        "The components table is the end state",
        "The architecture end state defines every component of the system. Each component has a status, and a query returns any state of the system. There are no phases.",
        "",
    ),
    "one-status-everywhere": (
        "One status everywhere",
        "Every row in every table has the same status: proposed, open, active, blocked or closed. A row closed without being finished says why under Dropped.",
        "",
    ),
    "links-up-and-down": (
        "Every row links up and down",
        "Every row lists what is upstream and downstream of it, in any table, and every link is written on both sides. A row cannot be closed while something upstream of it is open. It can be started.",
        "",
    ),
    "all-work-is-an-activity": (
        "All work is an activity",
        "All work belongs to an activity, and the founder agrees to it before it starts.",
        "",
    ),
    "findings-become-goals-first": (
        "Findings become goals and activities first",
        "Each finding gets a goal and activities, linked to the components it concerns, before anyone works on it.",
        "",
    ),
    "work-open-first": (
        "Work on what is open, highest priority first",
        "Work on what is open, highest priority first, and read the decisions that apply to it before starting.",
        "",
    ),
    "closed-needs-a-proof": (
        "Closed needs a proof",
        "A part is closed only when a test proves it works.",
        "",
    ),
    "commits-name-the-activity": (
        "A commit names its activity",
        "A commit names its activity, and never skips the checks.",
        "",
    ),
    "a-changed-decision-is-a-new-row": (
        "A changed decision is a new row",
        "A changed decision is a new row with the old one upstream. The old row gets a Dropped reason and its text is left alone.",
        "",
    ),
    "decisions-in-the-founders-words": (
        "A decision is written in the founder's words",
        "A decision is written in the founder's words. A reason is never invented, and an agent's proposal stays proposed until the founder agrees.",
        "",
    ),
    "ask-before-cost-or-risk": (
        "Ask before cost, risk or exposure",
        "Ask the founder before anything that costs money, is hard to undo, or is seen by others.",
        "",
    ),
    "never-expose-keys": (
        "Never expose a key",
        "Never print, copy or commit a key or password.",
        "",
    ),
    "minutes-every-session": (
        "Every session ends with minutes",
        "Every session ends with minutes: what was discussed, what is still open, and links to the decisions and activities.",
        "",
    ),
    "times-from-the-clock": ("Row times come from the clock", "Row times come from the clock.", ""),
    "no-static-docs": (
        "No static documents",
        "There are no static documents. What we settled goes in decisions, what was said goes in minutes, and what exists goes in components. Anything else is generated from those.",
        "",
    ),
}

GUIDE_HEAD = "# {name} - agent guide\n\n{purpose}\n\n"
GUIDE = """`db/` is the control plane and the only record. **The decisions are the rules**{claim}.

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
"""
POINTER = (
    "\n## Control plane\n\nRead `AGENTS.md` first. `db/` is the control plane, and the decisions in it are the rules.\n"
)

NO_ROM = 'command -v romyko >/dev/null || { echo "commit refused: romyko is not on PATH. Install the romyko package as a tool." >&2; exit 1; }'

COMMIT_MSG = f"""#!/bin/sh
# Refuses a commit that names no activity, or one that does not exist, is not agreed, or was closed before.
{NO_ROM}
# The message is read by the command and never by the shell, so nothing written in it can act as an option.
romyko agreed --message "$1"
"""

PRE_COMMIT = f"""#!/bin/sh
# Refuses a commit that fails the checks, or that differs from the files being checked.
{NO_ROM}
if ! git diff --quiet || [ -n "$(git ls-files --others --exclude-standard)" ]; then
  echo "commit refused: some changes are not staged, so the check would not match the commit" >&2
  exit 1
fi
# The control plane's checks always run. A project's own `make check` runs after them.
checks="romyko check && romyko prove"
if [ -f Makefile ] && grep -q '^check:' Makefile; then checks="$checks && make check"; fi
# Git points hooks at its own repository; tests that make their own repositories must not inherit that.
env -u GIT_DIR -u GIT_INDEX_FILE -u GIT_WORK_TREE -u GIT_PREFIX sh -c "$checks" || {{ echo "commit refused: the checks failed" >&2; exit 1; }}
"""
HOOKS = {"commit-msg": COMMIT_MSG, "pre-commit": PRE_COMMIT}


def schema(table: str) -> str:
    own, sections, prose = TABLES[table]
    stamps = FIELD.format(name="created", type="datetime", required="false") + FIELD.format(
        name="modified", type="datetime", required="false"
    )
    wanted = "".join(
        f"  {name}:\n    type: markdown\n    required: {str(required).lower()}\n"
        for name, required in (*sections, ("Dropped", False))
    )
    rules = "  reject_unknown_frontmatter: true\n  reject_unknown_sections: true\n  reject_duplicate_sections: true\n"
    return (
        f"---\ntype: schema\ntable: {table}\nprimary_key: path\n\nfrontmatter:\n{SHARED_FIELDS}{own}{stamps}\n"
        f"h1:\n  required: false\n\nsections:\n{wanted}\nrules:\n{rules}---\n\n# {table}\n\n{prose}\n"
    )


def database(name: str) -> str:
    views = "".join(f"- name: {view}\n  query: {query}\n" for view, query in VIEWS.items())
    return (
        f"---\ntype: database\nname: {json.dumps(name)}\nviews:\n{views}---\n\n# {name}\n\n"
        "The control plane. One folder per table, one Markdown file per row.\n\n"
        "Every table has the same `status`, `upstream` and `downstream` fields. "
        "A reference is written `table/row.md` and may point into any table.\n\n"
        "Upstream is what has to be closed before this row can be closed. It does not have to be closed before "
        "this row is started. An activity is upstream of the part it delivers. A part is upstream of the group "
        "it belongs to and of the goal that needs it. A decision is upstream of the rows it is about, and a minute "
        "of the decisions and activities that came out of it. Every link is written on both sides.\n"
    )


class Seed:
    """Rows to write. A link is given once, as downstream, and the upstream side is derived."""

    ORDER = ("title", "status", "kind", "technology", "priority", "owner", "decided", "held", "proof", "upstream")
    LISTS = ("downstream", "reads", "writes", "calls", "sends", "runs")

    def __init__(self) -> None:
        self.rows: dict[str, tuple[dict[str, object], dict[str, str]]] = {}
        self.today = date.today().isoformat()

    def add(
        self, id: str, title: str, status: str, down: list[str], sections: dict[str, str], **fields: object
    ) -> None:
        self.rows[id] = ({"title": title, "status": status, "downstream": down, **fields}, sections)

    def component(
        self, name: str, title: str, kind: str, status: str, down: list[str], purpose: str, **fields: object
    ) -> None:
        self.add(f"components/{name}.md", title, status, down, {"Purpose": purpose}, kind=kind, **fields)

    def decisions(self, about: dict[str, list[str]]) -> None:
        """The starting decisions, each pointed at the rows it is about."""
        for name, (title, decision, why) in DECISIONS.items():
            sections = {"Decision": decision, **({"Why": why} if why else {})}
            self.add(f"decisions/{name}.md", title, "closed", about.get(name, []), sections, decided=self.today)

    def write(self, db: Path) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        up: dict[str, list[str]] = defaultdict(list)
        for id, (fields, _) in self.rows.items():
            for target in fields["downstream"]:  # type: ignore[attr-defined]
                if target not in self.rows:
                    raise KeyError(f"{id}: {target} does not exist")
                up[target].append(id)
        for id, (fields, sections) in self.rows.items():
            (db / id).write_text(
                self.render({**fields, "upstream": sorted(up[id]), "created": now, "modified": now}, sections)
            )

    def render(self, fields: dict[str, object], sections: dict[str, str]) -> str:
        lines = ["---"]
        for key in (*self.ORDER, *self.LISTS, "created", "modified"):
            value = fields.get(key)
            if isinstance(value, list):
                lines += [f"{key}:", *(f"  - {v}" for v in value)] if value else []
            elif value is not None:
                lines.append(f"{key}: {json.dumps(str(value), ensure_ascii=False)}")
        lines.append("---")
        for heading, body in sections.items():
            lines += ["", f"## {heading}", "", body]
        return "\n".join(lines) + "\n"


def starter(seed: Seed) -> None:
    """A project that passes every check and has nothing real in it yet."""
    c, control = seed.component, ["components/control.md"]
    c("system", "The system", "group", "active", [], "Everything this repository holds. Give it the project's name.")
    c(
        "founder",
        "Founder",
        "actor",
        "closed",
        [],
        "Decides. Agrees to an activity before it starts.",
        calls=["components/harness.md"],
    )
    c(
        "harness",
        "Harness",
        "external",
        "closed",
        [],
        "The one application. The founder asks, and every query, presentation and piece of work goes through it.",
        runs=["components/agent.md"],
    )
    c(
        "agent",
        "Agent",
        "actor",
        "closed",
        [],
        "Does the work an activity describes, and answers the founder from the rows.",
        reads=["components/agent-guide.md", "components/control-db.md"],
        writes=["components/control-db.md"],
        calls=["components/romyko.md"],
    )
    c(
        "romyko",
        "Romyko",
        "external",
        "closed",
        [],
        "The `romyko` command: status, checks, proofs, links and diagrams.",
        reads=["components/control-db.md"],
    )
    c(
        "control",
        "Control",
        "group",
        "closed",
        ["components/system.md", "goals/same-workflow.md"],
        "The project's record of itself, and what keeps it true.",
    )
    c(
        "control-db",
        "Control tables",
        "table",
        "closed",
        control,
        "Components, goals, activities, decisions and minutes, one Markdown file per row.",
        technology="MDQL",
        proof="romyko check",
    )
    c(
        "agent-guide",
        "Agent guide",
        "document",
        "closed",
        control,
        "Tells an agent what the project is and sends it to the decisions. Holds no rules.",
        technology="Markdown",
        proof="grep -q db/decisions/ AGENTS.md",
    )
    c(
        "commit-gate",
        "Commit gate",
        "process",
        "closed",
        control,
        "Refuses a commit that fails the checks or names no agreed activity.",
        technology="Git hook",
        proof="romyko check",
        calls=["components/romyko.md"],
    )
    c(
        "example-app",
        "Example app",
        "group",
        "open",
        ["components/system.md", "goals/example-goal.md"],
        "Placeholder. Replace with the first real part of the system.",
    )
    c(
        "example-service",
        "Example service",
        "process",
        "open",
        ["components/example-app.md"],
        "Placeholder. Something that runs.",
        technology="Replace me",
        reads=["components/example-store.md"],
        writes=["components/example-store.md"],
    )
    c(
        "example-store",
        "Example store",
        "table",
        "open",
        ["components/example-app.md"],
        "Placeholder. Something that holds data.",
        technology="Replace me",
    )

    seed.add(
        "goals/same-workflow.md",
        "Every session works the same way",
        "active",
        [],
        {
            "Outcome": "A new agent knows the method before it touches anything.",
            "Measure": "A fresh session can say what is open, and under which decisions, from this repository alone.",
        },
    )
    seed.add(
        "goals/end-state-described.md",
        "The end state is described",
        "open",
        [],
        {
            "Outcome": "Every part of the real system is a component row.",
            "Measure": "`SELECT path FROM components WHERE title LIKE 'Example%'` returns nothing.",
        },
    )
    seed.add(
        "goals/example-goal.md",
        "Example goal",
        "open",
        [],
        {
            "Outcome": "Placeholder. What the project wants, in one sentence.",
            "Measure": "Placeholder. How anyone can tell it has been met.",
        },
    )

    built = [f"components/{n}.md" for n in ("control-db", "agent-guide", "commit-gate")]
    seed.add(
        "activities/set-up-control-plane.md",
        "Set up the control plane",
        "closed",
        built,
        {"Done when": "`romyko check` and `romyko prove` pass.", "Steps": "- [x] `romyko init`"},
        priority="P0",
        owner="agent",
    )
    seed.add(
        "activities/describe-end-state.md",
        "Describe the end state",
        "open",
        ["goals/end-state-described.md", "activities/build-example-service.md"],
        {
            "Done when": "The components table describes the finished system and no placeholder row is left.",
            "Steps": "- [ ] Say what the project is in `AGENTS.md`\n- [ ] Replace the example components with real ones, down to parts somebody could build and test\n- [ ] Replace the example goal\n- [ ] Replace the example activity with the work that delivers the first parts\n- [ ] `romyko diagram`, then `romyko check`\n- [ ] Write minutes that carry over the questions still open",
        },
        priority="P0",
        owner="founder",
    )
    seed.add(
        "activities/build-example-service.md",
        "Build the example service",
        "open",
        ["components/example-service.md", "components/example-store.md"],
        {
            "Done when": "Placeholder. The service and its store each have a proof that passes.",
            "Steps": "- [ ] Placeholder step",
        },
        priority="P1",
        owner="agent",
    )
    seed.add(
        f"minutes/{seed.today}-bootstrap.md",
        "Bootstrap",
        "closed",
        ["activities/set-up-control-plane.md"],
        {
            "Discussed": "- `romyko init` wrote the control plane into this repository.\n- The method arrived as the starting rows in `decisions`. Nothing in them is specific to this project yet.\n- The components, goals and activities named Example are placeholders.",
            "Open questions": "- What is the end state of this project? See `activities/describe-end-state.md`.",
        },
        held=seed.today,
    )
    seed.decisions(
        {
            "one-application": ["components/harness.md"],
            "llms-grok-through-the-control-plane": ["components/control.md"],
            "one-repository": ["components/system.md"],
            "decisions-are-the-rules": ["components/agent-guide.md"],
            "end-state-is-components": ["components/control-db.md"],
            "one-status-everywhere": ["components/control-db.md"],
            "links-up-and-down": ["components/control-db.md"],
            "times-from-the-clock": ["components/control-db.md"],
            "all-work-is-an-activity": ["components/commit-gate.md"],
            "commits-name-the-activity": ["components/commit-gate.md"],
        }
    )


def hooks_path(root: Path) -> str:
    found = subprocess.run(["git", "config", "core.hooksPath"], cwd=root, check=False, capture_output=True, text=True)
    return found.stdout.strip()


def write_hooks(root: Path) -> None:
    (root / "hooks").mkdir(exist_ok=True)
    for hook, text in HOOKS.items():
        (root / "hooks" / hook).write_text(text)
        (root / "hooks" / hook).chmod(0o755)
    switch_on_hooks(root)


def git_top(root: Path) -> Path | None:
    found = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=root, check=False, capture_output=True, text=True
    )
    return Path(found.stdout.strip()).resolve() if found.returncode == 0 and found.stdout.strip() else None


def misplaced(root: Path) -> str:
    """The hooks belong to the repository, so a control plane further down has no gate at all."""
    top = git_top(root)
    return (
        "" if top in (None, root.resolve()) else f"the repository starts at {top}, and the control plane belongs there"
    )


def switch_on_hooks(root: Path) -> None:
    """A clone does not carry the hooks path, so every command sets it again."""
    if (root / "hooks").is_dir() and git_top(root) == root.resolve() and hooks_path(root) != "hooks":
        subprocess.run(["git", "config", "core.hooksPath", "hooks"], cwd=root, check=False, capture_output=True)


def hook_problems(root: Path) -> list[str]:
    """A hook is a tracked file, so a commit can empty it. The check after that commit says so."""
    if git_top(root) is None:
        return []
    if misplaced(root):
        return [f"db/: {misplaced(root)}, so no commit is checked"]
    return [
        f"hooks/{hook}: not the control plane's hook, run `romyko hooks`"
        for hook, text in HOOKS.items()
        if not (root / "hooks" / hook).is_file() or (root / "hooks" / hook).read_text() != text
    ]


def guide_text() -> str:
    return GUIDE.replace("{claim}", ", and this guide holds none of its own")


def write_guide(root: Path, name: str, purpose: str) -> None:
    """A repository that already has a guide keeps it, and gets the control plane added at the end."""
    guide, claude = root / "AGENTS.md", root / "CLAUDE.md"
    if guide.exists():
        guide.write_text(guide.read_text().rstrip() + "\n\n## Control plane\n\n" + GUIDE.replace("{claim}", ""))
    else:
        guide.write_text(GUIDE_HEAD.format(name=name, purpose=purpose) + guide_text())
    if not claude.exists() and not claude.is_symlink():
        claude.symlink_to("AGENTS.md")
    elif claude.resolve() != guide.resolve():
        claude.write_text(claude.read_text().rstrip() + "\n" + POINTER)


def skeleton(root: Path, name: str, purpose: str) -> None:
    """Everything except the rows."""
    write_guide(root, name, purpose)
    for table in TABLES:
        (root / "db" / table).mkdir(parents=True)
        (root / "db" / table / "_mdql.md").write_text(schema(table))
    (root / "db/_mdql.md").write_text(database(name))
    write_hooks(root)
    ignore = root / ".gitignore"
    if ".mdql" not in (ignore.read_text() if ignore.exists() else ""):
        with ignore.open("a") as file:
            file.write(".mdql*\n")


def draw(root: Path) -> None:
    project = MdqlSource(root / "db").project()
    (root / "diagrams").mkdir(exist_ok=True)
    (root / "diagrams/architecture.md").write_text(Mermaid(project).render())


def init(root: Path, name: str) -> None:
    if (root / "db").exists():
        raise FileExistsError("db is already here; romyko init only starts a control plane, it never replaces one")
    for hook in HOOKS:
        if (root / "hooks" / hook).exists():
            raise FileExistsError(
                f"hooks/{hook} is already here; move what it does into `make check`, which the gate runs, and delete it"
            )
    if misplaced(root):
        raise FileExistsError(f"{misplaced(root)}. Run romyko init there")
    if (root / "CLAUDE.md").is_symlink() and not (root / "CLAUDE.md").exists():
        raise FileExistsError("CLAUDE.md is a link to a file that is not there; remove it and run romyko init again")
    if hooks_path(root) not in ("", "hooks"):
        raise FileExistsError(f"git already takes its hooks from {hooks_path(root)}; romyko init would switch that off")
    skeleton(root, name, "Say in one sentence what this project is.")
    seed = Seed()
    starter(seed)
    seed.write(root / "db")
    draw(root)


DEFAULTS = {"status": "proposed", "priority": "P2", "owner": "agent", "kind": "process"}
BLANK = "Replace me."


def carried_over(db: Path) -> str:
    """What the session before left open. A new minute starts from it, so nothing drops off the list unanswered."""
    rows, _ = Database(str(db)).table("minutes").load()
    last = max(rows, key=lambda r: (str(r.get("held") or ""), str(r["path"])), default=None)
    return ((last or {}).get("Open questions") or "").strip()


def new_row(db: Path, table: str, name: str, title: str, given: dict[str, str]) -> str:
    """A row an agent may write without knowing the schema: stamped, every required part present, proposed.

    Minutes are the exception. They record what was said, so they are closed from the start.
    """
    id = links.row_id(db, f"{table}/{name}")
    if (db / id).exists():
        raise FileExistsError(f"{id} is already there")
    links.every(Database(str(db)), db)
    spec = links.spec(db, table)
    known = spec.get("frontmatter") or {}
    links.validate(table, known, given)
    seed = Seed()
    fields: dict[str, object] = {"title": title}
    for field, rule in known.items():
        if rule.get("required") and field != "title":
            fallback = seed.today if rule.get("type") == "date" else (rule.get("enum") or [BLANK])[0]
            fields[field] = DEFAULTS.get(field, fallback)
    fields.update({"status": "closed"} if table == "minutes" else {})
    fields.update(given)
    now = datetime.now().isoformat(timespec="seconds")
    sections = {s: BLANK for s, rule in (spec.get("sections") or {}).items() if rule.get("required")}
    if table == "minutes" and carried_over(db):
        sections["Open questions"] = carried_over(db)
    (db / id).write_text(seed.render({**fields, "created": now, "modified": now}, sections))
    blank = ", ".join(s for s, body in sections.items() if body == BLANK)
    return f"{id} written as {fields['status']}. Fill in: {blank}"
