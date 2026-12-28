from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

STATUSES = ("proposed", "open", "active", "blocked", "closed")
SHARED = ("status", "upstream", "downstream")
REQUIRED = ("title", *SHARED)
AGREED = ("open", "active", "blocked")
LINK_KINDS = ("reads", "writes", "calls", "sends", "runs")
NOT_OURS = ("actor", "external", "group")


@dataclass(frozen=True)
class Link:
    source: str
    kind: str
    target: str


@dataclass(frozen=True)
class Table:
    name: str
    fields: frozenset[str]
    statuses: tuple[str, ...]
    sections: tuple[str, ...] = ()


@dataclass(frozen=True)
class Row:
    """One row of any table. The id is `table/row.md`, which is also how other rows refer to it."""

    id: str
    title: str
    status: str
    upstream: tuple[str, ...] = ()
    downstream: tuple[str, ...] = ()
    blocked_by: str | None = None
    kind: str | None = None
    proof: str | None = None
    priority: str | None = None
    owner: str | None = None
    date: str = ""
    links: tuple[Link, ...] = ()
    body: tuple[tuple[str, str], ...] = ()

    def section(self, name: str) -> str:
        return dict(self.body).get(name, "")

    @property
    def dropped(self) -> str:
        return self.section("Dropped")

    @property
    def steps(self) -> str:
        return self.section("Steps")

    @property
    def table(self) -> str:
        return self.id.split("/")[0]

    @property
    def name(self) -> str:
        return self.id.split("/")[-1].removesuffix(".md")

    @property
    def is_open(self) -> bool:
        return self.status != "closed"

    @property
    def stands(self) -> bool:
        """Closed and not dropped: a live part, a met goal, finished work, a decision in force."""
        return self.status == "closed" and not self.dropped

    @property
    def is_ours(self) -> bool:
        return self.table == "components" and self.kind not in NOT_OURS


@dataclass(frozen=True)
class Project:
    rows: dict[str, Row] = field(default_factory=dict)
    tables: dict[str, Table] = field(default_factory=dict)

    def of(self, table: str) -> list[Row]:
        return [r for r in self.rows.values() if r.table == table]

    def end_state(self) -> list[Row]:
        return [c for c in self.of("components") if not c.dropped]

    def is_group(self, id: str) -> bool:
        return id in self.rows and self.rows[id].table == "components" and self.rows[id].kind == "group"

    def group_of(self, row: Row) -> str | None:
        return next((d for d in row.downstream if self.is_group(d)), None)

    def parts(self, group: str | None) -> list[Row]:
        return [c for c in self.of("components") if self.group_of(c) == group]

    def below(self, row: Row) -> set[str]:
        """The row and everything downstream of it, however far."""
        seen: set[str] = set()
        queue = [row.id]
        while queue:
            current = queue.pop()
            if current not in seen and current in self.rows:
                seen.add(current)
                queue.extend(self.rows[current].downstream)
        return seen

    def in_force(self) -> list[Row]:
        return [d for d in self.of("decisions") if d.stands]

    def decisions_for(self, row: Row) -> list[Row]:
        """A decision about a row applies to the work that feeds it, so one about a group covers its parts."""
        touched = self.below(row)
        return [d for d in self.in_force() if touched & set(d.downstream)]

    def proofs(self) -> list[str]:
        return sorted({c.proof for c in self.of("components") if c.stands and c.is_ours and c.proof})

    def needs_founder(self) -> list[Row]:
        """Everything proposed, any decision that is not settled, and the open work that is the founder's own."""
        mine = [a for a in self.of("activities") if a.owner == "founder" and a.status in ("open", "active")]
        unsettled = [r for r in self.rows.values() if r.status == "proposed" or (r.table == "decisions" and r.is_open)]
        return sorted(unsettled, key=lambda r: r.id) + self.ranked(mine)

    def waits_for(self, row: Row) -> list[str]:
        """What still has to close before this row can."""
        return [u for u in row.upstream if self.rows[u].is_open]

    def can_close(self) -> list[Row]:
        """Agreed rows with something upstream and nothing left open there."""
        return [
            r
            for r in self.rows.values()
            if r.status in AGREED and r.table != "activities" and r.upstream and not self.waits_for(r)
        ]

    def open_questions(self) -> tuple[str, str]:
        """From the latest session. Each minute carries over what is still open, so the last one is the whole list."""
        last = max(self.of("minutes"), key=lambda m: (m.date, m.id), default=None)
        return (last.id, last.section("Open questions")) if last else ("", "")

    def ranked(self, rows: Iterable[Row]) -> list[Row]:
        return sorted(rows, key=lambda r: (r.priority or "", r.id))
