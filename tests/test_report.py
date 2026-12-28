from __future__ import annotations

from pathlib import Path

from romyko import report
from romyko.model import Row
from romyko.source import MdqlSource

from .conftest import project

RULE = Row(
    "decisions/tidy.md", "Tidy", "closed", downstream=("components/box.md",), body=(("Decision", "Keep it tidy."),)
)
WIDE = Row("decisions/ask.md", "Ask", "closed", body=(("Decision", "Ask first."),))
OLD = Row("decisions/old.md", "Old", "closed", downstream=("components/box.md",), body=(("Dropped", "replaced"),))
IDEA = Row("decisions/idea.md", "Idea", "proposed", downstream=("components/box.md",))
DOUBT = Row("decisions/doubt.md", "Doubt", "open")
BOX = Row(
    "components/box.md",
    "Box",
    "open",
    kind="group",
    upstream=("components/lid.md", "decisions/idea.md", "decisions/old.md", "decisions/tidy.md"),
    downstream=("goals/dry.md",),
)
LID = Row(
    "components/lid.md",
    "Lid",
    "open",
    kind="process",
    upstream=("activities/ask.md", "activities/make.md"),
    downstream=("components/box.md",),
)
USER = Row("components/user.md", "User", "closed", kind="actor")
MAKE = Row(
    "activities/make.md", "Make the lid", "open", priority="P1", owner="agent", downstream=("components/lid.md",)
)
ASK = Row(
    "activities/ask.md", "Choose a colour", "open", priority="P0", owner="founder", downstream=("components/lid.md",)
)
DRY = Row("goals/dry.md", "Stays dry", "active", upstream=("components/box.md",))
WORLD = project(RULE, WIDE, OLD, IDEA, DOUBT, BOX, LID, USER, MAKE, ASK, DRY)


def section(text: str, title: str) -> str:
    return text.split(f"\n{title}:\n")[1].split("\n\n")[0]


def test_a_decision_about_a_group_applies_to_work_on_its_parts() -> None:
    assert [d.name for d in WORLD.decisions_for(MAKE)] == ["tidy"]


def test_only_a_closed_decision_that_was_not_dropped_is_in_force() -> None:
    assert [d.name for d in WORLD.in_force()] == ["tidy", "ask"]


def test_status_puts_what_needs_the_founder_in_one_place() -> None:
    needs = section(report.status(WORLD), "Needs the founder")
    assert "decisions/idea.md" in needs and "activities/ask.md" in needs and "activities/make.md" not in needs


def test_a_decision_that_is_neither_agreed_nor_dropped_needs_the_founder() -> None:
    assert "decisions/doubt.md" in section(report.status(WORLD), "Needs the founder")


def test_status_tells_an_agent_what_it_can_start_and_under_which_decisions() -> None:
    agents = section(report.status(WORLD), "Open, an agent can start these")
    assert "activities/make.md" in agents and "decisions: tidy" in agents and "activities/ask.md" not in agents


def test_status_counts_only_the_parts_we_build() -> None:
    assert report.status(WORLD).splitlines()[0] == "1 parts to build: 1 open"


def test_status_names_the_goals_not_met_and_what_each_waits_for() -> None:
    goals = section(report.status(WORLD), "Goals not met")
    assert "goals/dry.md" in goals and "cannot close before: components/box.md" in goals
    assert "components/lid.md" in section(report.status(WORLD), "Parts not built")


def test_status_says_what_can_be_closed_once_everything_upstream_is() -> None:
    done = project(
        Row("components/lid.md", "Lid", "active", kind="process", upstream=("activities/make.md",)),
        Row("activities/make.md", "Make", "closed", priority="P1", owner="agent", downstream=("components/lid.md",)),
    )
    assert "components/lid.md" in section(
        report.status(done), "Nothing upstream of these is open. Close each once its proof passes or its measure holds"
    )
    assert "components/lid.md" not in section(
        report.status(WORLD), "Nothing upstream of these is open. Close each once its proof passes or its measure holds"
    )


def test_a_brief_gives_the_row_its_neighbours_and_the_rules_in_full() -> None:
    text = report.brief(WORLD, MAKE)
    assert text.startswith("activities/make.md  [open]  P1, agent\nMake the lid")
    assert "Downstream, waits for this:" in text and "components/lid.md" in text
    assert "Decisions about this and what it feeds:\n  tidy: Keep it tidy." in text
    assert "Decisions about the whole project:\n  ask: Ask first." in text


def test_rules_is_every_decision_in_force_in_full() -> None:
    assert report.rules(WORLD) == "  tidy: Keep it tidy.\n  ask: Ask first."


def test_open_questions_come_from_the_session_held_last_whatever_its_file_is_called() -> None:
    old = Row("minutes/zz-kickoff.md", "Kickoff", "closed", date="2020-01-01", body=(("Open questions", "- old"),))
    new = Row("minutes/aa-retro.md", "Retro", "closed", date="2027-01-05", body=(("Open questions", "- new"),))
    assert project(old, new).open_questions() == ("minutes/aa-retro.md", "- new")


def test_status_ends_with_the_questions_the_last_session_left(started: Path) -> None:
    text = report.status(MdqlSource(started / "db").project())
    assert "Open questions, from the last minutes (minutes/" in text
    assert "What is the end state of this project?" in text


def test_status_as_data_says_the_same(started: Path) -> None:
    data = report.data(MdqlSource(started / "db").project())
    assert [r["id"] for r in data["needs_founder"]] == ["activities/describe-end-state.md"]
    assert data["parts"] == {"closed": 3, "open": 2}
    assert len(data["decisions_in_force"]) == 19
    assert [g["id"] for g in data["goals_not_met"]] == [
        "goals/end-state-described.md",
        "goals/example-goal.md",
        "goals/same-workflow.md",
    ]
