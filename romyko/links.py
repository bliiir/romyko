"""Changes to rows. Doing them by hand is where a link ends up on one side, or a value outside its schema."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import yaml
from mdql import Database

LISTS = ("upstream", "downstream", "reads", "writes", "calls", "sends", "runs")
NAME = re.compile(r"[a-z0-9][a-z0-9-]*")


def tables(db: Path) -> list[str]:
    return sorted(p.parent.name for p in db.glob("*/_mdql.md"))


def row_id(db: Path, text: str) -> str:
    """The only way a command turns what it was given into a path, so none of them can reach outside the tables."""
    table, _, name = text.removesuffix(".md").partition("/")
    if table not in tables(db) or not NAME.fullmatch(name):
        known = ", ".join(tables(db))
        raise ValueError(f"{text} is not a row. Name one as table/row, in lower case with hyphens. Tables: {known}")
    return f"{table}/{name}.md"


def spec(db: Path, table: str) -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load((db / table / "_mdql.md").read_text().split("---")[1])
    return loaded


def validate(table: str, fields: dict[str, Any], given: dict[str, str]) -> None:
    for field, value in given.items():
        rule = fields.get(field)
        if field in ("created", "modified"):
            raise ValueError(f"{field} comes from the clock and is not set by hand")
        if rule is None:
            raise ValueError(f"{table} has no field {field}")
        if rule.get("type") == "string[]":
            raise ValueError(f"{field} is a list. Use `romyko link` for upstream and downstream, or edit the row")
        if rule.get("enum") and value not in rule["enum"]:
            raise ValueError(f"{field} must be one of {', '.join(rule['enum'])}")


def every(database: Database, db: Path) -> dict[str, dict[str, Any]]:
    """Refuses while any row does not fit its schema, because such a row would be skipped without a word."""
    rows: dict[str, dict[str, Any]] = {}
    for table in tables(db):
        loaded, errors = database.table(table).load()
        if errors:
            listed = "\n".join(f"{table}/{e}" for e in errors)
            raise ValueError(f"{listed}\nfix the rows above first, then run this again")
        rows.update({f"{table}/{r['path']}": r for r in loaded})
    return rows


def put(database: Database, id: str, fields: dict[str, Any]) -> None:
    table, name = id.split("/")
    database.table(table).update(name, fields)


def below(rows: dict[str, dict[str, Any]], start: str) -> set[str]:
    seen: set[str] = set()
    queue = [start]
    while queue:
        current = queue.pop()
        if current not in seen and current in rows:
            seen.add(current)
            queue.extend(rows[current].get("downstream") or [])
    return seen


def link(db: Path, upstream: str, downstream: str, remove: bool = False) -> str:
    up, down = row_id(db, upstream), row_id(db, downstream)
    database = Database(str(db))
    rows = every(database, db)
    missing = [id for id in (up, down) if id not in rows]
    if up == down:
        raise ValueError(f"{up} cannot be upstream of itself")
    if not remove and missing:
        raise FileNotFoundError(f"{missing[0]} does not exist")
    if not remove and up in below(rows, down):
        raise ValueError(f"{down} is already upstream of {up}, so this would be a cycle")
    for id, field, other in ((up, "downstream", down), (down, "upstream", up)):
        if id in rows:
            listed = [v for v in rows[id].get(field) or [] if v != other]
            put(database, id, {field: sorted(listed if remove else [*listed, other])})
    return f"{up} is {'no longer' if remove else 'now'} upstream of {down}"


def swapped(values: list[str], old: str, new: str | None) -> list[str]:
    return [v for v in values if v != old] if new is None else [new if v == old else v for v in values]


def replace(database: Database, rows: dict[str, dict[str, Any]], old: str, new: str | None) -> int:
    """Points every reference to one row at another, or takes them away. Says how many rows changed."""
    changed = 0
    for id, row in rows.items():
        fields = {f: swapped(row[f], old, new) for f in LISTS if old in (row.get(f) or [])}
        if fields and id != old:
            put(database, new if id == old and new else id, fields)
            changed += 1
    return changed


def committed(db: Path, row: str) -> bool:
    """Whether a commit names this activity.

    A status can be set back by hand, so refusing on one refuses nothing. A commit message cannot be
    changed once it is shared, and `Activity:` is the only place outside db/ that holds a row's name.
    """
    table, _, name = row.partition("/")
    if table != "activities":
        return False
    found = subprocess.run(
        ["git", "log", "-E", "--format=%H", f"--grep=^Activity: {name.removesuffix('.md')}$"],
        cwd=db.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(found.stdout.strip())


def rename(db: Path, row: str, name: str) -> str:
    old = row_id(db, row)
    new = row_id(db, f"{old.split('/')[0]}/{name.split('/')[-1]}")
    database = Database(str(db))
    rows = every(database, db)
    if old not in rows:
        raise FileNotFoundError(f"{old} does not exist")
    if (db / new).exists():
        raise FileExistsError(f"{new} is already there")
    if committed(db, old):
        raise ValueError(f"{old} is named by a commit, and a name a commit holds stays")
    (db / old).rename(db / new)
    return f"{old} is now {new}, and {replace(Database(str(db)), rows, old, new)} rows that referred to it follow"


def remove(db: Path, row: str) -> str:
    old = row_id(db, row)
    database = Database(str(db))
    rows = every(database, db)
    if old not in rows:
        raise FileNotFoundError(f"{old} does not exist")
    if committed(db, old):
        raise ValueError(f"{old} is named by a commit, and a row a commit names stays")
    if rows[old].get("status") == "closed":
        raise ValueError(f"{old} is closed, and a closed row stays. Give it a Dropped section that says why instead")
    (db / old).unlink()
    return f"{old} is gone, and {replace(Database(str(db)), rows, old, None)} rows no longer refer to it"


def set_fields(db: Path, row: str, given: dict[str, str]) -> str:
    id = row_id(db, row)
    database = Database(str(db))
    rows = every(database, db)
    if id not in rows:
        raise FileNotFoundError(f"{id} does not exist")
    if not given:
        raise ValueError("set takes a row and what to change: romyko set activities/fix-login status=active")
    validate(id.split("/")[0], spec(db, id.split("/")[0]).get("frontmatter") or {}, given)
    waiting = [u for u in rows[id].get("upstream") or [] if rows.get(u, {}).get("status") != "closed"]
    if given.get("status") == "closed" and waiting and not (rows[id].get("Dropped") or "").strip():
        raise ValueError(f"{id} cannot be closed while {', '.join(waiting)} upstream of it is not")
    put(database, id, dict(given))
    return f"{id}: {', '.join(f'{k} is now {v}' for k, v in given.items())}"
