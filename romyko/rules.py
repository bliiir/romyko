"""The rules MDQL cannot check: references into any table, both sides of a link, order and coverage."""

from __future__ import annotations

import re
from collections import Counter
from graphlib import CycleError, TopologicalSorter

from romyko.model import AGREED, REQUIRED, STATUSES, Project, Row

UNTICKED = re.compile(r"^\s*[-*+] \[ \]", re.MULTILINE)


def problems(project: Project) -> list[str]:
    return (
        schemas(project)
        or dangling(project)
        or cycles(project)
        or [
            *mirrored(project),
            *repeated(project),
            *closing(project),
            *states(project),
            *coverage(project),
            *unproven(project),
            *groups(project),
            *links(project),
        ]
    )


def schemas(project: Project) -> list[str]:
    return [
        *(
            f"{t.name}: the schema has no {f} field"
            for t in project.tables.values()
            for f in REQUIRED
            if f not in t.fields
        ),
        *(
            f"{t.name}: status must be exactly {', '.join(STATUSES)}"
            for t in project.tables.values()
            if "status" in t.fields and t.statuses != STATUSES
        ),
    ]


def dangling(project: Project) -> list[str]:
    return [
        f"{row.id}: {reference} does not exist"
        for row in project.rows.values()
        for reference in (*row.upstream, *row.downstream, *(link.target for link in row.links))
        if reference not in project.rows
    ]


def cycles(project: Project) -> list[str]:
    found = []
    try:
        TopologicalSorter({r.id: set(r.upstream) for r in project.rows.values()}).prepare()
    except CycleError as error:
        found = [f"cycle: {' -> '.join(error.args[1])}"]
    return found


def mirrored(project: Project) -> list[str]:
    waits = {(u, r.id) for r in project.rows.values() for u in r.upstream}
    feeds = {(r.id, d) for r in project.rows.values() for d in r.downstream}
    return [
        *(f"{a}: add {b} to downstream, it lists {a} as upstream" for a, b in sorted(waits - feeds)),
        *(f"{b}: add {a} to upstream, it lists {b} as downstream" for a, b in sorted(feeds - waits)),
    ]


def repeated(project: Project) -> list[str]:
    return [
        f"{row.id}: {reference} is listed {n} times in {field}"
        for row in project.rows.values()
        for field in ("upstream", "downstream")
        for reference, n in Counter(getattr(row, field)).items()
        if n > 1
    ]


def closing(project: Project) -> list[str]:
    """Upstream gates closing and nothing else: a row may be started whatever is upstream of it."""
    return [
        f"{row.id}: closed while {u} upstream of it is {project.rows[u].status}"
        for row in project.rows.values()
        for u in row.upstream
        if row.stands and project.rows[u].is_open
    ]


def states(project: Project) -> list[str]:
    return [f"{row.id}: {fault}" for row in project.rows.values() for fault in faults(project, row)]


def faults(project: Project, row: Row) -> list[str]:
    upstream = [project.rows[u] for u in row.upstream]
    return [
        *(["blocked without blocked_by"] if row.status == "blocked" and not row.blocked_by else []),
        *(["has a Dropped reason but is not closed"] if row.dropped and row.is_open else []),
        *(["closed with steps left and no Dropped reason"] if row.stands and UNTICKED.search(row.steps) else []),
        *(f"waits for {u.id}, which was dropped" for u in upstream if row.is_open and u.dropped),
        *(f"{name} still says Replace me." for name, body in row.body if body == "Replace me."),
    ]


def coverage(project: Project) -> list[str]:
    return [
        *(
            f"{c.id}: {c.status} but no agreed activity delivers it"
            for c in project.of("components")
            if c.is_ours and c.status in AGREED and not delivered(project, c)
        ),
        *(
            f"{g.id}: nothing upstream; link the components or activities it needs"
            for g in project.of("goals")
            if (g.status in AGREED or g.stands) and not g.upstream
        ),
        *(
            f"{a.id}: nothing downstream; link the goal or component it serves"
            for a in project.of("activities")
            if not a.downstream
        ),
        *unlinked(project),
    ]


def unlinked(project: Project) -> list[str]:
    """A part joined to nothing is a part nobody has said how to build. Groups are joined by what they hold."""
    joined = {end for row in project.rows.values() for link in row.links for end in (link.source, link.target)}
    return [
        f"{c.id}: acts on nothing and nothing acts on it; say what it reads, writes, calls, sends or runs"
        for c in project.end_state()
        if c.kind != "group" and c.id not in joined
    ]


def delivered(project: Project, component: Row) -> bool:
    """By work the founder agreed to. Finished work counts, so the activity may close before the part does."""
    work = [project.rows[u] for u in component.upstream if project.rows[u].table == "activities"]
    return any(a.status in AGREED or a.stands for a in work)


def unproven(project: Project) -> list[str]:
    return [
        f"{c.id}: closed without a proof" for c in project.of("components") if c.is_ours and c.stands and not c.proof
    ]


def groups(project: Project) -> list[str]:
    components = project.of("components")
    return [
        *(f"{c.id}: group has no parts" for c in components if c.kind == "group" and not project.parts(c.id)),
        *(
            f"{c.id}: belongs to {len(inside)} groups, a part has one"
            for c in components
            if len(inside := [d for d in c.downstream if project.is_group(d)]) > 1
        ),
    ]


def links(project: Project) -> list[str]:
    every = [link for row in project.rows.values() for link in row.links]
    return [
        *(f"{link.source}: {link.kind} itself" for link in every if link.source == link.target),
        *(
            f"{link.source}: {link.kind} {link.target}, but {end} is a group; link its parts"
            for link in every
            for end in (link.source, link.target)
            if project.is_group(end)
        ),
        *(
            f"{link.source}: {link.kind} {link.target} is listed {n} times"
            for link, n in Counter(every).items()
            if n > 1
        ),
    ]
