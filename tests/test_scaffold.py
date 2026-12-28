from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from romyko import rules, scaffold
from romyko.__main__ import main
from romyko.source import MdqlSource

from .conftest import fill, git


def test_a_new_project_breaks_no_rule(started: Path) -> None:
    project = MdqlSource(started / "db").project()
    assert rules.problems(project) == []
    assert len(project.in_force()) == len(scaffold.DECISIONS)


def test_a_new_project_passes_its_checks_and_proofs_straight_after_init(started: Path) -> None:
    for command in ("check", "prove"):
        done = subprocess.run(["romyko", command], cwd=started, capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr


def test_a_proof_that_fails_without_saying_anything_is_still_a_failure(started: Path) -> None:
    """The guide's proof is `grep -q`, which says nothing at all when it fails."""
    (started / "AGENTS.md").write_text("nothing\n")
    done = subprocess.run(["romyko", "prove"], cwd=started, capture_output=True, text=True)
    assert done.returncode == 1
    assert "proof failed: grep -q db/decisions/ AGENTS.md" in done.stdout


def test_a_new_project_has_placeholders_and_an_activity_to_replace_them(started: Path) -> None:
    project = MdqlSource(started / "db").project()
    assert project.rows["components/example-service.md"].status == "open"
    assert project.rows["activities/describe-end-state.md"].owner == "founder"
    assert (started / "CLAUDE.md").resolve() == started / "AGENTS.md"
    assert git(started, "config", "core.hooksPath").stdout.strip() == "hooks"


def test_init_never_replaces_a_romyko(started: Path) -> None:
    with pytest.raises(FileExistsError):
        scaffold.init(started, "again")
    assert main(["init", "--root", str(started)]) == 1


def test_init_leaves_a_hook_that_was_already_there(tmp_path: Path) -> None:
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks/pre-commit").write_text("mine\n")
    with pytest.raises(FileExistsError, match="hooks/pre-commit is already here"):
        scaffold.init(tmp_path, "demo")
    assert (tmp_path / "hooks/pre-commit").read_text() == "mine\n" and not (tmp_path / "db").exists()


def test_init_does_not_switch_off_hooks_kept_somewhere_else(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "core.hooksPath", ".husky")
    with pytest.raises(FileExistsError, match=".husky"):
        scaffold.init(tmp_path, "demo")


def test_a_repository_with_its_own_guide_keeps_it_and_gains_the_romyko(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Mine\n\nUse tabs.\n")
    (tmp_path / "CLAUDE.md").write_text("Be brief.\n")
    scaffold.init(tmp_path, "demo")
    guide = (tmp_path / "AGENTS.md").read_text()
    assert guide.startswith("# Mine\n\nUse tabs.\n\n## Control plane\n") and "db/decisions/" in guide
    assert (tmp_path / "CLAUDE.md").read_text().startswith("Be brief.\n") and "AGENTS.md" in (
        tmp_path / "CLAUDE.md"
    ).read_text()
    assert rules.problems(MdqlSource(tmp_path / "db").project()) == []


def test_a_project_name_may_hold_anything(tmp_path: Path) -> None:
    scaffold.init(tmp_path, "a: b")
    assert rules.problems(MdqlSource(tmp_path / "db").project()) == []


def test_every_starting_decision_is_dated_today_and_stamped(started: Path) -> None:
    text = (started / "db/decisions/one-application.md").read_text()
    assert f'decided: "{scaffold.Seed().today}"' in text and f'created: "{scaffold.Seed().today}T' in text


def test_a_new_row_is_proposed_stamped_and_valid_without_knowing_the_schema(started: Path) -> None:
    assert main(["new", "activities", "fix-login", "Fix the login", "priority=P1", "--root", str(started)]) == 0
    assert main(["link", "activities/fix-login", "goals/example-goal", "--root", str(started)]) == 0
    project = MdqlSource(started / "db").project()
    row = project.rows["activities/fix-login.md"]
    assert (row.status, row.priority, row.owner, row.section("Done when")) == ("proposed", "P1", "agent", "Replace me.")
    assert "created:" in (started / "db/activities/fix-login.md").read_text()
    assert rules.problems(project) == ["activities/fix-login.md: Done when still says Replace me."]
    fill(started / "db/activities/fix-login.md")
    assert rules.problems(MdqlSource(started / "db").project()) == []


def test_a_new_row_is_refused_when_it_names_a_field_the_table_does_not_have(started: Path) -> None:
    assert main(["new", "goals", "fast", "Fast", "colour=red", "--root", str(started)]) == 1
    assert main(["new", "nothing", "x", "X", "--root", str(started)]) == 1
    assert main(["new", "activities", "w", "W", "owner=nobody", "--root", str(started)]) == 1
    assert main(["new", "activities", "w", "W", "stray", "--root", str(started)]) == 1
    assert not (started / "db/goals/fast.md").exists() and not (started / "db/activities/w.md").exists()


@pytest.mark.parametrize("name", ["../../oops", "Bad Name", "Build_Greeter", "_mdql"])
def test_a_new_row_stays_inside_its_table_and_has_a_name_a_commit_can_use(started: Path, name: str) -> None:
    before = sorted(p.name for p in started.rglob("*.md"))
    assert main(["new", "activities", name, "T", "--root", str(started)]) == 1
    assert sorted(p.name for p in started.rglob("*.md")) == before


def test_new_minutes_are_closed_and_carry_over_what_the_last_session_left_open(started: Path) -> None:
    assert main(["new", "minutes", "2099-01-01-next", "Next", "--root", str(started)]) == 0
    project = MdqlSource(started / "db").project()
    minute = project.rows["minutes/2099-01-01-next.md"]
    assert minute.status == "closed" and "What is the end state of this project?" in minute.section("Open questions")
    assert rules.problems(project) == ["minutes/2099-01-01-next.md: Discussed still says Replace me."]


def test_a_title_may_start_with_a_hyphen_after_two_of_them(started: Path) -> None:
    assert main(["new", "goals", "urgent", "--root", str(started), "--", "--urgent fix"]) == 0
    assert MdqlSource(started / "db").project().rows["goals/urgent.md"].title == "--urgent fix"


def test_init_stops_before_writing_when_the_guide_link_points_nowhere(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").symlink_to("missing.md")
    with pytest.raises(FileExistsError, match="CLAUDE.md is a link"):
        scaffold.init(tmp_path, "demo")
    assert not (tmp_path / "db").exists()


def test_a_guide_that_has_rules_of_its_own_is_not_told_it_has_none(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Mine\n\nUse tabs.\n")
    scaffold.init(tmp_path, "demo")
    assert "holds none of its own" not in (tmp_path / "AGENTS.md").read_text()
