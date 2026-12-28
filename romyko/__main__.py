from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

import yaml
from mdql.errors import MdqlError

from romyko import history, links, measure, report, rules, scaffold
from romyko.diagram import Mermaid
from romyko.model import Project
from romyko.source import InvalidDatabase, MdqlSource

READS = ("status", "rules", "brief", "state", "measure", "diagram", "check", "prove", "agreed")
WRITES = ("init", "new", "set", "link", "unlink", "rename", "remove", "hooks")
TAKES = {"brief": 1, "link": 2, "unlink": 2, "rename": 2, "remove": 1}
NONE = ("status", "rules", "state", "measure", "diagram", "check", "prove", "hooks", "agreed")
HELP = """\
start     init [name]                      write a control plane into this repository
read      status [--json]                  what needs the founder, what is open, the decisions in force
          rules                            every decision in force, in full
          brief <table/row>                one row, what is around it and the decisions that apply
          state [--on <date>]              what was closed on a day, read from git
          measure                          throughput and stability over the row history
          query "<sql>" [mdql options]     any other question, answered by MDQL
change    new <table> <name> "<title>" [field=value ...]
          set <table/row> field=value ...  closing is refused while something upstream is open
          link <upstream> <downstream>     unlink undoes it
          rename <table/row> <name>
          remove <table/row>
          diagram                          redraw diagrams/architecture.md
          Put -- before a title or value that starts with a hyphen.
gate      check                            rows, links, order, coverage, hooks, generated files
          prove                            the proof of every closed part
          hooks                            write the two git hooks again
"""


def find_root(start: Path) -> Path:
    """The nearest folder upwards with a control plane, so a command works from anywhere in the repository."""
    return next((p for p in (start, *start.parents) if (p / "db/_mdql.md").is_file()), start)


class App:
    def __init__(self, project: Project, root: Path, options: argparse.Namespace) -> None:
        self.project = project
        self.root = root
        self.options = options
        self.outputs: dict[Path, Callable[[], str]] = {root / "diagrams/architecture.md": Mermaid(project).render}

    def check(self) -> int:
        stale = [
            f"{path.name}: out of date, run `romyko diagram`"
            for path, render in self.outputs.items()
            if not path.exists() or path.read_text() != render()
        ]
        found = [*stale, *scaffold.hook_problems(self.root)]
        print("\n".join(found) or f"ok: {self.size()}")
        return int(bool(found))

    def diagram(self) -> int:
        for path, render in self.outputs.items():
            path.parent.mkdir(exist_ok=True)
            path.write_text(render())
        print(f"drawn from {self.size()}")
        return 0

    def status(self) -> int:
        print(json.dumps(report.data(self.project), indent=2) if self.options.json else report.status(self.project))
        return 0

    def rules(self) -> int:
        print(report.rules(self.project))
        return 0

    def brief(self) -> int:
        id = links.row_id(self.root / "db", self.options.rows[0])
        if id not in self.project.rows:
            raise FileNotFoundError(f"{id} does not exist")
        print(report.brief(self.project, self.project.rows[id]))
        return 0

    def state(self) -> int:
        """What stood on a day, from git, because that is the only record of when a status changed."""
        on = self.options.on or date.today()
        found = history.history(self.root)
        standing = history.closed_on(found, on)
        print(f"closed on {on}: {len(standing)} of {len(history.state(found, on))} rows that existed")
        print("\n".join(f"  {row}" for row in standing) or "  none")
        return 0

    def measure(self) -> int:
        """The framework's own claim, which this is here to show wrong."""
        print(measure.report(measure.figures(history.history(self.root), datetime.now().astimezone())))
        return 0

    def prove(self) -> int:
        """Runs the proof of every closed part, from the root, so a part in any language can have one.

        All at once, because a proof waiting its turn is what sets the pace of a commit.
        """
        proofs = self.project.proofs()
        with ThreadPoolExecutor(max_workers=max(len(proofs), 1)) as pool:
            ran = list(pool.map(self.run_proof, proofs))
        failed = [
            f"proof failed: {proof}" + (f"\n{said}" if said else "")
            for proof, said in zip(proofs, ran, strict=True)
            if said is not None
        ]
        print("\n".join(failed) or f"ok: {len(proofs)} proofs")
        return int(bool(failed))

    def run_proof(self, proof: str) -> str | None:
        """What a proof said when it failed, and None when it passed. A silent proof such as `grep -q` says nothing."""
        done = subprocess.run(proof, shell=True, cwd=self.root, capture_output=True, text=True)
        return (done.stdout + done.stderr).strip() if done.returncode else None

    def agreed(self) -> int:
        """For the commit-msg hook. An activity a commit names is agreed, and open unless this commit closes it."""
        message = self.options.message.read_text() if self.options.message else ""
        named = [
            line.removeprefix("Activity:").strip() for line in message.splitlines() if line.startswith("Activity:")
        ]
        refused = [reason for name in named if (reason := self.refusal(name))]
        refused = refused if named else ["add a line 'Activity: <id>', naming a row in db/activities/"]
        print("\n".join(f"commit refused: {r}" for r in refused), file=sys.stderr, end="\n" if refused else "")
        return int(bool(refused))

    def refusal(self, name: str) -> str:
        row = self.project.rows.get(f"activities/{name}.md") if links.NAME.fullmatch(name) else None
        if row is None:
            return f"there is no activity {name}"
        if row.status == "proposed":
            return f"{name} is only proposed"
        # The window is two commits: the one that closed it, which may be amended, and one after. An amended
        # commit is compared with itself at HEAD, so the commit before is asked as well. With no commit before,
        # nothing closed it earlier than HEAD, so the first commit of a repository can be amended like any other.
        if row.status == "closed" and self.was_closed(name, "HEAD") and self.was_closed(name, "HEAD~1"):
            return f"{name} was closed before this commit"
        return ""

    def git(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", *arguments], cwd=self.root, check=False, capture_output=True, text=True)

    def was_closed(self, name: str, revision: str) -> bool:
        """A commit that is not there closed nothing, so the answer for it is no."""
        if self.git("rev-parse", "--verify", "--quiet", revision).returncode:
            return False
        shown = self.git("show", f"{revision}:db/activities/{name}.md")
        parts = shown.stdout.split("---")
        return shown.returncode == 0 and len(parts) > 2 and (yaml.safe_load(parts[1]) or {}).get("status") == "closed"

    def size(self) -> str:
        return ", ".join(f"{len(self.project.of(t))} {t}" for t in self.project.tables)


def pairs(rows: list[str]) -> dict[str, str]:
    stray = [r for r in rows if "=" not in r]
    if stray:
        raise ValueError(f"{stray[0]} is not field=value")
    return dict(r.split("=", 1) for r in rows)


def write(command: str, root: Path, rows: list[str]) -> str:
    db = root / "db"
    if command == "init":
        scaffold.init(root, rows[0] if rows else root.resolve().name)
        return "control plane written. Next: romyko status"
    if command == "hooks":
        scaffold.write_hooks(root)
        return "hooks written and switched on"
    if command == "new":
        if len(rows) < 3:
            raise ValueError('new takes a table, a name and a title: romyko new activities fix-login "Fix the login"')
        return scaffold.new_row(db, rows[0], rows[1], rows[2], pairs(rows[3:]))
    if command == "set":
        if not rows:
            raise ValueError("set takes a row and what to change: romyko set activities/fix-login status=active")
        return links.set_fields(db, rows[0], pairs(rows[1:]))
    if command == "rename":
        return links.rename(db, rows[0], rows[1])
    if command == "remove":
        return links.remove(db, rows[0])
    return links.link(db, rows[0], rows[1], remove=command == "unlink")


def query(root: Path, arguments: list[str]) -> int:
    beside = Path(sys.executable).parent / "mdql"
    mdql = str(beside) if beside.is_file() else shutil.which("mdql")
    if not mdql or not arguments:
        print(
            'query takes SQL: romyko query "SELECT path, status FROM components"' if mdql else "mdql is not installed"
        )
        return 1
    return subprocess.run([mdql, "query", str(root / "db"), *arguments], check=False).returncode


def main(arguments: list[str]) -> int:
    if arguments[:1] == ["query"]:
        return query(find_root(Path.cwd()), arguments[1:])
    parser = argparse.ArgumentParser(
        prog="romyko",
        usage="romyko <command> [rows]",
        epilog=HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", choices=[*READS, *WRITES, "query"], help=argparse.SUPPRESS, metavar="command")
    parser.add_argument("rows", nargs="*", help=argparse.SUPPRESS)
    parser.add_argument("--root", type=Path, help="the repository, when not run from inside it")
    parser.add_argument("--json", action="store_true", help="status as data")
    parser.add_argument("--on", type=date.fromisoformat, default=None, help="the day state reads; today by default")
    parser.add_argument("--message", type=Path, help=argparse.SUPPRESS)
    options = parser.parse_intermixed_args(arguments)
    command, rows = options.command, options.rows
    wanted = TAKES.get(command, 0 if command in NONE else None)
    if wanted is not None and len(rows) != wanted:
        print(f"{command} takes {wanted or 'no'} row{'s' * (wanted != 1)}, named as table/row", file=sys.stderr)
        return 1
    root = options.root or (Path.cwd() if command == "init" else find_root(Path.cwd()))
    if command != "init" and not (root / "db/_mdql.md").is_file():
        print("there is no control plane here. `romyko init` starts one", file=sys.stderr)
        return 1
    try:
        if command in WRITES:
            print(write(command, root, rows))
            scaffold.switch_on_hooks(root)
            return 0
        scaffold.switch_on_hooks(root)
        project = MdqlSource(root / "db").project()
        found = rules.problems(project)
        # Rows that break a rule can still be read and drawn. They cannot pass a check or count as proven.
        if found and command in ("check", "prove"):
            print("\n".join(found), file=sys.stderr)
            return 1
        if found and command != "agreed":
            print(f"{len(found)} problems, see `romyko check`", file=sys.stderr)
        return int(getattr(App(project, root, options), command)())
    except InvalidDatabase as error:
        print(f"{error}\nthe rows above do not fit their schema. Nothing can be read until they do", file=sys.stderr)
    except (FileExistsError, FileNotFoundError, ValueError, MdqlError) as error:
        print(error, file=sys.stderr)
    return 1


def run() -> None:
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    run()
