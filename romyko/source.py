from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from mdql import Database

from romyko.model import LINK_KINDS, Link, Project, Row, Table


class InvalidDatabase(Exception):
    pass


class MdqlSource:
    """Reads every table in the folder, so a table a project adds is checked like the five it starts with."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.database = Database(str(path))

    def project(self) -> Project:
        names = sorted(p.parent.name for p in self.path.glob("*/_mdql.md"))
        tables = {name: self.table(name) for name in names}
        rows = [row(tables[name], r) for name in names for r in self.load(name)]
        return Project(rows={r.id: r for r in rows}, tables=tables)

    def table(self, name: str) -> Table:
        text = (self.path / name / "_mdql.md").read_text()
        schema = yaml.safe_load(text.split("---")[1])
        fields = schema.get("frontmatter") or {}
        statuses = tuple((fields.get("status") or {}).get("enum") or ())
        return Table(name, frozenset(fields), statuses, tuple(schema.get("sections") or {}))

    def load(self, name: str) -> list[dict[str, Any]]:
        rows, errors = self.database.table(name).load()
        if errors:
            raise InvalidDatabase("\n".join(f"{name}/{e}" for e in errors))
        return sorted(rows, key=lambda r: str(r["path"]))


def row(table: Table, record: dict[str, Any]) -> Row:
    id = f"{table.name}/{record['path']}"
    return Row(
        id=id,
        title=record.get("title") or str(record["path"]).removesuffix(".md"),
        status=record.get("status") or "",
        upstream=tuple(record.get("upstream") or ()),
        downstream=tuple(record.get("downstream") or ()),
        blocked_by=record.get("blocked_by"),
        kind=record.get("kind"),
        proof=record.get("proof"),
        priority=record.get("priority"),
        owner=record.get("owner"),
        date=str(record.get("held") or record.get("decided") or ""),
        links=tuple(Link(id, kind, target) for kind in LINK_KINDS for target in record.get(kind) or ()),
        body=tuple((s, record[s].strip()) for s in table.sections if (record.get(s) or "").strip()),
    )
