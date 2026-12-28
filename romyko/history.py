"""What the rows did, read from git, because a row's own stamps can be typed by hand.

Git is the only record of when a status changed. `created` and `modified` say when a file was
written, which an agent can set to anything, and neither says a row went from open to closed.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

DROPPED = "## Dropped"


@dataclass(frozen=True)
class Event:
    """One thing that happened to one row: it appeared, it went, or a field was set to a value."""

    at: datetime
    row: str
    field: str
    value: str = ""


def history(root: Path) -> list[Event]:
    """Oldest first. Renames are read as a row going and another arriving, which is what they are here."""
    if not committed(root):
        return []
    log = subprocess.run(
        ["git", "log", "--reverse", "--no-renames", "--format=C%cI", "-p", "--", "db/"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if log.returncode:
        raise RuntimeError(log.stderr.strip() or "git log failed")
    return events(log.stdout)


def committed(root: Path) -> bool:
    """A repository with no commits has no history, which is not an error. Nor is no repository at all."""
    found = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=root, capture_output=True, text=True, check=False
    )
    return found.returncode == 0


def events(log: str) -> list[Event]:
    found: list[Event] = []
    at: datetime | None = None
    row: str | None = None
    gone: str | None = None
    for line in log.splitlines():
        if line.startswith("C2"):
            at = datetime.fromisoformat(line[1:])
        elif line.startswith("--- "):
            gone = row_name(line[4:])
        elif line.startswith("+++ "):
            row = row_name(line[4:])
            found += [Event(at, gone, "removed")] if at and gone and not row else []
            found += [Event(at, row, "added")] if at and row and not gone else []
        elif at and row:
            found += [Event(at, row, *pair)] if (pair := setting(line)) else []
    return found


def row_name(path: str) -> str | None:
    """`b/db/goals/fast.md` is `goals/fast.md`. /dev/null, and anything outside db/, is nothing."""
    inside = path[2:] if path[:2] in ("a/", "b/") else ""
    name = inside.removeprefix("db/").removesuffix(".md") if inside.startswith("db/") else None
    return name if name and not name.endswith("_mdql") else None


def setting(line: str) -> tuple[str, str] | None:
    """A status written into a row, or the Dropped section arriving, which is how a row is undone here."""
    if line.rstrip() == f"+{DROPPED}":
        return ("dropped", "")
    key, _, rest = line[1:].partition(": ")
    return ("status", rest.strip().strip('"')) if line.startswith("+") and key == "status" and rest else None


def state(events: list[Event], on: date) -> dict[str, str]:
    """Every row that existed at the end of that day, with the status it held then."""
    standing: dict[str, str] = {}
    for event in events:
        if event.at.date() > on:
            break
        if event.field == "removed":
            standing.pop(event.row, None)
        elif event.field == "status":
            standing[event.row] = event.value
        elif event.field == "added":
            standing.setdefault(event.row, "")
    return standing


def closed_on(events: list[Event], on: date, table: str = "components") -> list[str]:
    standing = state(events, on).items()
    return sorted(row for row, status in standing if status == "closed" and row.startswith(f"{table}/"))
