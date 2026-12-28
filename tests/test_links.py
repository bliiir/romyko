from __future__ import annotations

from pathlib import Path

import pytest

from romyko import links, rules
from romyko.__main__ import main
from romyko.source import MdqlSource

UP, DOWN = "components/example-store", "goals/example-goal"


def test_a_link_is_written_on_both_sides(started: Path) -> None:
    assert main(["link", UP, DOWN, "--root", str(started)]) == 0
    project = MdqlSource(started / "db").project()
    assert "goals/example-goal.md" in project.rows["components/example-store.md"].downstream
    assert "components/example-store.md" in project.rows["goals/example-goal.md"].upstream
    assert rules.problems(project) == []


def test_linking_twice_changes_nothing_and_unlinking_takes_both_sides_away(started: Path) -> None:
    db = started / "db"
    links.link(db, UP, DOWN)
    links.link(db, UP, DOWN)
    assert MdqlSource(db).project().rows["goals/example-goal.md"].upstream.count("components/example-store.md") == 1
    links.link(db, UP, DOWN, remove=True)
    project = MdqlSource(db).project()
    assert "components/example-store.md" not in project.rows["goals/example-goal.md"].upstream
    assert "goals/example-goal.md" not in project.rows["components/example-store.md"].downstream


def test_a_link_to_a_row_that_is_not_there_is_refused(started: Path) -> None:
    with pytest.raises(FileNotFoundError, match="goals/nowhere.md"):
        links.link(started / "db", UP, "goals/nowhere")
    assert main(["link", UP, "goals/nowhere", "--root", str(started)]) == 1


def test_a_link_that_would_close_a_circle_is_refused_before_it_is_written(started: Path) -> None:
    with pytest.raises(ValueError, match="cycle"):
        links.link(started / "db", "goals/example-goal", "components/example-service")
    assert rules.problems(MdqlSource(started / "db").project()) == []


def test_a_row_can_be_removed_with_every_reference_to_it(started: Path) -> None:
    """What read and wrote it is left saying it acts on nothing, which the checker then asks about."""
    assert main(["remove", "components/example-store", "--root", str(started)]) == 0
    project = MdqlSource(started / "db").project()
    assert "components/example-store.md" not in project.rows
    assert project.rows["components/example-service.md"].links == ()
    assert rules.problems(project) == [
        "components/example-service.md: acts on nothing and nothing acts on it; "
        "say what it reads, writes, calls, sends or runs"
    ]


def test_a_row_can_be_renamed_and_every_reference_follows(started: Path) -> None:
    assert main(["rename", "components/example-service", "greeter", "--root", str(started)]) == 0
    project = MdqlSource(started / "db").project()
    assert "components/greeter.md" in project.rows["activities/build-example-service.md"].downstream
    assert "components/greeter.md" in project.rows["components/example-app.md"].upstream
    assert rules.problems(project) == []
    assert main(["rename", "components/greeter", "example-store", "--root", str(started)]) == 1


def test_one_side_of_a_link_can_be_taken_away_after_the_other_row_is_gone(started: Path) -> None:
    (started / "db/goals/example-goal.md").unlink()
    assert main(["unlink", "components/example-app", "goals/example-goal", "--root", str(started)]) == 0
    assert (
        "goals/example-goal.md" not in MdqlSource(started / "db").project().rows["components/example-app.md"].downstream
    )


@pytest.mark.parametrize("row", ["../AGENTS", "components/_mdql", "nothing/x", "components/../../AGENTS"])
def test_no_command_reaches_a_file_that_is_not_a_row(started: Path, row: str) -> None:
    for command in (["remove", row], ["rename", row, "x"], ["brief", row], ["set", row, "status=open"]):
        assert main([*command, "--root", str(started)]) == 1
    assert (started / "AGENTS.md").is_file() and (started / "db/components/_mdql.md").is_file()


def test_a_closed_row_is_never_removed(started: Path) -> None:
    assert main(["remove", "decisions/never-expose-keys", "--root", str(started)]) == 1
    assert (started / "db/decisions/never-expose-keys.md").is_file()


def test_a_status_is_set_by_command_and_checked_against_the_schema(started: Path) -> None:
    assert main(["set", "activities/build-example-service", "status=active", "--root", str(started)]) == 0
    assert MdqlSource(started / "db").project().rows["activities/build-example-service.md"].status == "active"
    assert main(["set", "activities/build-example-service", "status=live", "--root", str(started)]) == 1
    assert main(["set", "activities/build-example-service", "colour=red", "--root", str(started)]) == 1
    assert main(["set", "activities/build-example-service", "upstream=x", "--root", str(started)]) == 1


def test_closing_is_refused_at_the_edit_while_something_upstream_is_open(
    started: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["set", "components/example-store", "status=closed", "--root", str(started)]) == 1
    assert "cannot be closed while activities/build-example-service.md upstream of it is not" in capsys.readouterr().err
    assert main(["set", "activities/build-example-service", "status=closed", "--root", str(started)]) == 1
    assert main(["set", "activities/describe-end-state", "status=closed", "--root", str(started)]) == 0
    assert main(["set", "activities/build-example-service", "status=closed", "--root", str(started)]) == 0
    assert main(["set", "components/example-store", "status=closed", "proof=true", "--root", str(started)]) == 0


def test_nothing_is_changed_while_a_row_does_not_fit_its_schema(
    started: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    row = started / "db/components/example-store.md"
    row.write_text(row.read_text().replace('kind: "table"', 'kind: "tabel"'))
    assert main(["rename", "goals/example-goal", "g2", "--root", str(started)]) == 1
    assert "components/example-store.md" in capsys.readouterr().err
    assert (started / "db/goals/example-goal.md").is_file()


def test_a_value_mdql_refuses_is_reported_in_a_line(started: Path, capsys: pytest.CaptureFixture[str]) -> None:
    minute = next((started / "db/minutes").glob("2*.md")).stem
    assert main(["set", f"minutes/{minute}", "held=tomorrow", "--root", str(started)]) == 1
    assert "expected date" in capsys.readouterr().err
    assert main(["set", f"minutes/{minute}", "created=garbage", "--root", str(started)]) == 1
    assert "comes from the clock" in capsys.readouterr().err


def test_a_new_row_is_not_written_while_another_does_not_fit_its_schema(started: Path) -> None:
    row = started / "db/components/example-store.md"
    row.write_text(row.read_text().replace('kind: "table"', 'kind: "tabel"'))
    assert main(["new", "activities", "n", "N", "--root", str(started)]) == 1
    assert not (started / "db/activities/n.md").exists()
