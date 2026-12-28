"""What a session reads first, and what it reads before touching one row. Written for an LLM: plain, short, complete."""

from __future__ import annotations

from collections import Counter
from typing import Any

from romyko.model import STATUSES, Project, Row


def status(project: Project) -> str:
    work = project.of("activities")
    blocked = [r for r in project.rows.values() if r.status == "blocked"]
    unbuilt = [c for c in project.end_state() if c.is_ours and c.is_open]
    goals = [g for g in project.of("goals") if g.is_open]
    source, questions = project.open_questions()
    return "\n".join(
        [
            progress(project),
            *block("Needs the founder", [line(r) for r in project.needs_founder()]),
            *block(
                "Active",
                [t for a in project.ranked(a for a in work if a.status == "active") for t in describe(project, a)],
            ),
            *block(
                "Open, an agent can start these",
                [
                    t
                    for a in project.ranked(a for a in work if a.status == "open" and a.owner == "agent")
                    for t in describe(project, a)
                ],
            ),
            *block(
                "Nothing upstream of these is open. Close each once its proof passes or its measure holds",
                [line(r) for r in project.can_close()],
            ),
            *block("Blocked", [f"{line(r)}  - {r.blocked_by}" for r in blocked]),
            *block("Goals not met", [t for g in goals for t in (line(g), *waits(project, g))]),
            *block("Parts not built", [line(c) for c in unbuilt]),
            *settled(project),
            *(
                ["", f"Open questions, from the last minutes ({source}):", *(f"  {q}" for q in questions.splitlines())]
                if questions
                else []
            ),
        ]
    )


def block(title: str, lines: list[str]) -> list[str]:
    return ["", f"{title}:", *(lines or ["  none"])]


def line(row: Row) -> str:
    return f"  {row.status:<9} {row.id}  {row.title}"


def waits(project: Project, row: Row) -> list[str]:
    open_upstream = project.waits_for(row)
    return [f"{'':<12}cannot close before: {', '.join(open_upstream)}"] if open_upstream else []


def progress(project: Project) -> str:
    """Our own parts only. People and outside services are in the end state but nobody builds them."""
    parts = [c for c in project.end_state() if c.is_ours]
    counts = Counter(c.status for c in parts)
    shown = ", ".join(f"{counts[s]} {s}" for s in reversed(STATUSES) if counts[s])
    return f"{len(parts)} parts to build: {shown or 'none'}"


def describe(project: Project, activity: Row) -> list[str]:
    apply = ", ".join(d.name for d in project.decisions_for(activity))
    return [
        f"  {activity.priority} {activity.owner or '':<8} {activity.id}  {activity.title}",
        *waits(project, activity),
        *([f"{'':<12}decisions: {apply}"] if apply else []),
    ]


def settled(project: Project) -> list[str]:
    """Grouped by the row they are about, so a reader can find the rules for what they touch."""
    in_force = project.in_force()
    about = sorted({d for decision in in_force for d in decision.downstream})
    loose = [decision for decision in in_force if not decision.downstream]
    return [
        "",
        f"Decisions in force ({len(in_force)}), by what they are about. `romyko rules` prints them in full:",
        *(
            text
            for id in about
            for text in under(f"{project.rows[id].title} [{id}]", [d for d in in_force if id in d.downstream])
        ),
        *under("About the whole project", loose),
    ]


def under(title: str, decisions: list[Row]) -> list[str]:
    return [f"  {title}", *(f"      {d.name}: {d.title}" for d in decisions)] if decisions else []


def ruling(decision: Row) -> str:
    return f"  {decision.name}: {decision.section('Decision')}"


def rules(project: Project) -> str:
    """Every decision in force, in full. This is the whole rule book."""
    return "\n".join(ruling(d) for d in project.in_force())


def brief(project: Project, row: Row) -> str:
    """One row with everything around it: what it waits for, what waits for it, and the rules in full."""
    facts = [f for f in (row.kind, row.priority, row.owner, f"proof: {row.proof}" if row.proof else None) if f]
    acts = [f"  {link.kind} {link.target}" for link in row.links]
    acted = [
        f"  {link.source} {link.kind} this" for r in project.rows.values() for link in r.links if link.target == row.id
    ]
    about = [d for d in project.decisions_for(row) if d.id != row.id]
    everywhere = [d for d in project.in_force() if not d.downstream and d.id != row.id]
    return "\n".join(
        [
            f"{row.id}  [{row.status}]" + (f"  {', '.join(facts)}" if facts else ""),
            row.title,
            *(text for name, body in row.body for text in ("", f"## {name}", "", body)),
            *neighbours(project, "Upstream, has to close before this can", row.upstream),
            *neighbours(project, "Downstream, waits for this", row.downstream),
            *(["", "Acts on:", *acts] if acts else []),
            *(["", "Acted on by:", *acted] if acted else []),
            *(["", "Decisions about this and what it feeds:", *map(ruling, about)] if about else []),
            *(["", "Decisions about the whole project:", *map(ruling, everywhere)] if everywhere else []),
        ]
    )


def neighbours(project: Project, title: str, ids: tuple[str, ...]) -> list[str]:
    return ["", f"{title}:", *(line(project.rows[i]) for i in ids)] if ids else []


def data(project: Project) -> dict[str, Any]:
    """The status report as data, for a harness that wants to draw it its own way."""

    def plain(row: Row) -> dict[str, Any]:
        return {
            "id": row.id,
            "title": row.title,
            "status": row.status,
            "priority": row.priority,
            "owner": row.owner,
            "blocked_by": row.blocked_by,
            "upstream": list(row.upstream),
            "downstream": list(row.downstream),
            "cannot_close_before": project.waits_for(row),
            "decisions": [d.id for d in project.decisions_for(row)] if row.table == "activities" else [],
        }

    source, questions = project.open_questions()
    return {
        "parts": dict(Counter(c.status for c in project.end_state() if c.is_ours)),
        "needs_founder": [plain(r) for r in project.needs_founder()],
        "work": [plain(a) for a in project.ranked(project.of("activities")) if a.is_open],
        "can_close": [plain(r) for r in project.can_close()],
        "blocked": [plain(r) for r in project.rows.values() if r.status == "blocked"],
        "goals_not_met": [plain(g) for g in project.of("goals") if g.is_open],
        "parts_not_built": [plain(c) for c in project.end_state() if c.is_ours and c.is_open],
        "decisions_in_force": [
            {"id": d.id, "title": d.title, "decision": d.section("Decision"), "about": list(d.downstream)}
            for d in project.in_force()
        ],
        "open_questions": {"from": source, "text": questions},
    }
