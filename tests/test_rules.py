from __future__ import annotations

import pytest

from romyko import rules
from romyko.model import Link, Row, Table
from romyko.source import MdqlSource

from .conftest import ROOT, project

GOAL = Row("goals/g.md", "G", "open", upstream=("activities/a.md",))
WORK = Row("activities/a.md", "A", "open", downstream=("goals/g.md",))


def test_this_repository_breaks_none_of_its_own_rules() -> None:
    assert rules.problems(MdqlSource(ROOT / "db").project()) == []


def test_a_sound_pair_of_rows_passes() -> None:
    assert rules.problems(project(GOAL, WORK)) == []


def part(status: str, **fields: object) -> Row:
    return Row("components/p.md", "P", status, kind="process", **fields)  # type: ignore[arg-type]


# A part has to say how it connects, so a test about anything else needs something on the other end.
NEAR = Row(
    "components/q.md", "Q", "proposed", kind="table", links=(Link("components/q.md", "reads", "components/p.md"),)
)


BROKEN = [
    ([Row("activities/a.md", "A", "open", downstream=("goals/missing.md",))], "goals/missing.md does not exist"),
    ([GOAL, Row("activities/a.md", "A", "open")], "activities/a.md: add goals/g.md to downstream"),
    ([Row("goals/g.md", "G", "open"), WORK], "goals/g.md: add activities/a.md to upstream"),
    (
        [
            Row("goals/g.md", "G", "open", upstream=("goals/h.md",), downstream=("goals/h.md",)),
            Row("goals/h.md", "H", "open", upstream=("goals/g.md",), downstream=("goals/g.md",)),
        ],
        "cycle:",
    ),
    (
        [Row("goals/g.md", "G", "closed", upstream=("activities/a.md",)), WORK],
        "closed while activities/a.md upstream of it is open",
    ),
    ([Row("goals/g.md", "G", "blocked", upstream=("activities/a.md",)), WORK], "blocked without blocked_by"),
    ([Row("goals/g.md", "G", "open", upstream=("activities/a.md",), body=(("Dropped", "no"),)), WORK], "not closed"),
    (
        [GOAL, Row("activities/a.md", "A", "closed", downstream=("goals/g.md",), body=(("Dropped", "no"),))],
        "which was dropped",
    ),
    (
        [GOAL, Row("activities/a.md", "A", "closed", downstream=("goals/g.md",), body=(("Steps", "- [ ] one"),))],
        "steps left",
    ),
    ([part("open")], "open but no agreed activity delivers it"),
    ([Row("goals/g.md", "G", "closed")], "nothing upstream"),
    (
        [GOAL, Row("activities/a.md", "A", "closed", downstream=("goals/g.md",), body=(("Steps", "* [ ] one"),))],
        "steps left",
    ),
    (
        [Row("goals/g.md", "G", "open", upstream=("activities/a.md", "activities/a.md")), WORK],
        "is listed 2 times in upstream",
    ),
    ([part("closed")], "closed without a proof"),
    ([Row("goals/g.md", "G", "open")], "nothing upstream"),
    ([Row("activities/a.md", "A", "open")], "nothing downstream"),
    ([Row("components/g.md", "G", "open", kind="group")], "group has no parts"),
    ([part("proposed", links=(Link("components/p.md", "calls", "components/p.md"),))], "calls itself"),
    ([part("proposed")], "acts on nothing and nothing acts on it"),
]


@pytest.mark.parametrize(("rows", "reason"), BROKEN)
def test_a_broken_database_is_refused_with_the_reason(rows: list[Row], reason: str) -> None:
    assert any(reason in found for found in rules.problems(project(*rows))), rules.problems(project(*rows))


def test_a_row_may_be_started_while_something_upstream_of_it_is_open() -> None:
    started = Row("goals/g.md", "G", "active", upstream=("activities/a.md",))
    assert rules.problems(project(started, WORK)) == []


def test_a_dropped_row_may_close_before_what_is_upstream_of_it() -> None:
    dropped = Row("goals/g.md", "G", "closed", upstream=("activities/a.md",), body=(("Dropped", "not wanted"),))
    assert rules.closing(project(dropped, WORK)) == []


def test_a_proposed_part_needs_no_work_yet() -> None:
    assert rules.problems(project(part("proposed"), NEAR)) == []


def build(status: str) -> Row:
    return Row("activities/a.md", "A", status, priority="P1", owner="agent", downstream=("components/p.md",))


def test_work_that_is_only_proposed_does_not_let_a_part_start() -> None:
    started = part("active", upstream=("activities/a.md",))
    assert rules.problems(project(started, NEAR, build("proposed"))) == [
        "components/p.md: active but no agreed activity delivers it"
    ]


def test_the_work_closes_first_and_then_the_part_it_delivers() -> None:
    """Neither step may be refused, or the two rows could only ever be closed in one edit."""
    waiting = part("active", upstream=("activities/a.md",))
    proven = part("closed", upstream=("activities/a.md",), proof="true")
    assert rules.problems(project(waiting, NEAR, build("active"))) == []
    assert rules.problems(project(waiting, NEAR, build("closed"))) == []
    assert rules.problems(project(proven, NEAR, build("closed"))) == []
    assert rules.problems(project(proven, NEAR, build("active"))) == [
        "components/p.md: closed while activities/a.md upstream of it is active"
    ]


def test_a_part_is_linked_from_either_end_and_a_group_needs_no_link_of_its_own() -> None:
    """The group holding them is joined by its parts, so only the parts have to say how they act."""
    whole = Row("components/g.md", "G", "proposed", kind="group", upstream=("components/p.md", "components/q.md"))
    reads = part(
        "proposed", downstream=("components/g.md",), links=(Link("components/p.md", "reads", "components/q.md"),)
    )
    read = Row("components/q.md", "Q", "proposed", kind="table", downstream=("components/g.md",))
    assert rules.unlinked(project(whole, reads, read)) == []
    assert rules.unlinked(project(whole, reads, read, Row("components/z.md", "Z", "proposed", kind="process"))) == [
        "components/z.md: acts on nothing and nothing acts on it; say what it reads, writes, calls, sends or runs"
    ]


def test_a_part_belongs_to_one_group() -> None:
    groups = [Row(f"components/{n}.md", n, "open", kind="group", upstream=("components/p.md",)) for n in "xy"]
    inside = part("proposed", downstream=("components/x.md", "components/y.md"))
    assert "components/p.md: belongs to 2 groups, a part has one" in rules.problems(project(inside, *groups))


def test_a_table_a_project_adds_must_carry_the_same_three_fields() -> None:
    odd = project(GOAL, WORK)
    odd.tables["risks"] = Table("risks", frozenset({"title", "status"}), ("high", "low"))
    found = rules.problems(odd)
    assert "risks: the schema has no upstream field" in found
    assert "risks: the schema has no title field" not in found
    assert any(f.startswith("risks: status must be exactly proposed, open") for f in found)
