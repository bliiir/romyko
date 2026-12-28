from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from romyko import scaffold
from romyko.__main__ import main

from .conftest import ROOT, fill, git

NAMED = "work\n\nActivity: describe-end-state"


@pytest.fixture
def repository(started: Path) -> Path:
    """A new project with one activity that is only proposed, everything staged."""
    main(["new", "activities", "idea", "An idea", "--root", str(started)])
    main(["link", "activities/idea", "goals/example-goal", "--root", str(started)])
    fill(started / "db/activities/idea.md")
    git(started, "add", "-A")
    return started


def commit(folder: Path, message: str) -> str:
    result = git(folder, "commit", "-m", message)
    return "accepted" if result.returncode == 0 else result.stderr


def test_a_sound_commit_with_an_agreed_activity_is_accepted(repository: Path) -> None:
    assert commit(repository, NAMED) == "accepted"


def test_a_commit_with_rows_that_break_a_rule_is_refused(repository: Path) -> None:
    (repository / "db/goals/example-goal.md").unlink()
    git(repository, "add", "-A")
    assert "the checks failed" in commit(repository, NAMED)


def test_a_commit_with_a_proof_that_fails_is_refused(repository: Path) -> None:
    (repository / "AGENTS.md").write_text("nothing\n")
    git(repository, "add", "-A")
    assert "the checks failed" in commit(repository, NAMED)


def test_the_projects_own_make_check_runs_as_well_and_cannot_stand_in_for_the_romyko(repository: Path) -> None:
    (repository / "Makefile").write_text("check:\n\t@test ! -e broken\n")
    (repository / "broken").touch()
    git(repository, "add", "-A")
    assert "the checks failed" in commit(repository, NAMED)
    (repository / "broken").unlink()
    (repository / "db/goals/example-goal.md").unlink()
    git(repository, "add", "-A")
    assert "the checks failed" in commit(repository, NAMED)


def test_a_commit_that_leaves_changes_out_is_refused(repository: Path) -> None:
    (repository / "forgotten").touch()
    assert "not staged" in commit(repository, NAMED)


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        ("work", "add a line"),
        ("work\n\nActivity: missing", "there is no activity missing"),
        ("work\n\nActivity: idea", "idea is only proposed"),
        ("work\n\nActivity: describe-end-state\nActivity: idea", "idea is only proposed"),
    ],
)
def test_a_commit_without_an_agreed_activity_is_refused(repository: Path, message: str, reason: str) -> None:
    assert reason in commit(repository, message)


def test_work_cannot_be_filed_under_an_activity_that_was_closed_before(repository: Path) -> None:
    """Two commits back is before. The window is the closing commit and one after it, and no further."""
    assert commit(repository, NAMED) == "accepted"
    (repository / "one.txt").touch()
    git(repository, "add", "-A")
    assert commit(repository, "work\n\nActivity: set-up-control-plane") == "accepted"
    (repository / "later.txt").touch()
    git(repository, "add", "-A")
    assert "set-up-control-plane was closed before this commit" in commit(
        repository, "work\n\nActivity: set-up-control-plane"
    )


def test_the_first_commit_of_a_repository_can_be_amended(repository: Path) -> None:
    """There is no commit before it, so nothing closed the activity earlier than the commit being rewritten."""
    assert commit(repository, "start\n\nActivity: set-up-control-plane") == "accepted"
    assert git(repository, "rev-list", "--count", "HEAD").stdout.strip() == "1"
    amended = git(repository, "commit", "--amend", "-m", "start, reworded\n\nActivity: set-up-control-plane")
    assert amended.returncode == 0, amended.stderr
    assert git(repository, "rev-list", "--count", "HEAD").stdout.strip() == "1"


def test_proposed_is_seen_however_the_row_writes_it(repository: Path) -> None:
    row = repository / "db/activities/idea.md"
    row.write_text(row.read_text().replace('status: "proposed"', "status:   'proposed'"))
    git(repository, "add", "-A")
    assert "idea is only proposed" in commit(repository, "work\n\nActivity: idea")


def close_the_idea(repository: Path) -> str:
    assert commit(repository, NAMED) == "accepted"
    assert main(["set", "activities/idea", "status=closed", "--root", str(repository)]) == 0
    git(repository, "add", "-A")
    return commit(repository, "done\n\nActivity: idea")


def test_the_commit_that_closes_an_activity_may_name_it_and_may_be_amended(repository: Path) -> None:
    assert close_the_idea(repository) == "accepted"
    amended = git(repository, "commit", "--amend", "-m", "done, reworded\n\nActivity: idea")
    assert amended.returncode == 0, amended.stderr


def test_touching_a_closed_activity_does_not_open_it_for_more_work(repository: Path) -> None:
    assert close_the_idea(repository) == "accepted"
    (repository / "one.txt").touch()
    git(repository, "add", "-A")
    assert commit(repository, "tidy\n\nActivity: describe-end-state") == "accepted"
    row = repository / "db/activities/idea.md"
    row.write_text(row.read_text() + "\n")
    (repository / "two.txt").touch()
    git(repository, "add", "-A")
    assert "idea was closed before this commit" in commit(repository, "more\n\nActivity: idea")


def test_an_activity_line_that_names_nothing_usable_says_so(repository: Path) -> None:
    assert "there is no activity Build_Greeter" in commit(repository, "work\n\nActivity: Build_Greeter")


def test_a_clone_gets_its_gate_back_from_the_first_command_run_in_it(repository: Path, tmp_path: Path) -> None:
    assert commit(repository, NAMED) == "accepted"
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(repository), str(clone))
    assert git(clone, "config", "core.hooksPath").stdout.strip() == ""
    assert main(["new", "goals", "fast", "Fast", "--root", str(clone)]) == 0
    assert git(clone, "config", "core.hooksPath").stdout.strip() == "hooks"


def test_a_hook_that_was_emptied_fails_the_next_check_until_it_is_written_again(repository: Path) -> None:
    (repository / "hooks/pre-commit").write_text("#!/bin/sh\n")
    assert main(["check", "--root", str(repository)]) == 1
    assert main(["hooks", "--root", str(repository)]) == 0
    assert main(["check", "--root", str(repository)]) == 0


def test_without_plane_the_hook_says_so(repository: Path) -> None:
    for hook in ("pre-commit", "commit-msg"):
        bare = subprocess.run(
            ["/bin/sh", str(repository / "hooks" / hook)],
            cwd=repository,
            env={"PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
        )
        assert bare.returncode == 1 and "romyko is not on PATH" in bare.stderr


def test_the_hooks_in_this_repository_are_the_ones_a_new_project_gets() -> None:
    assert (ROOT / "hooks/commit-msg").read_text() == scaffold.COMMIT_MSG
    assert (ROOT / "hooks/pre-commit").read_text() == scaffold.PRE_COMMIT


def test_a_romyko_below_the_top_of_the_repository_is_refused(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    (tmp_path / "sub").mkdir()
    with pytest.raises(FileExistsError, match="the control plane belongs there"):
        scaffold.init(tmp_path / "sub", "demo")
    assert not (tmp_path / "sub/db").exists()


def test_a_romyko_moved_below_the_top_fails_its_check(repository: Path, tmp_path: Path) -> None:
    outer = tmp_path / "outer"
    outer.mkdir()
    git(outer, "init", "-q")
    for name in ("db", "diagrams", "hooks"):
        shutil.copytree(repository / name, outer / "sub" / name)
    assert main(["check", "--root", str(outer / "sub")]) == 1


@pytest.mark.parametrize("line", ["-h", "--help", "*", "describe-end-state --root /tmp", "--message x", ""])
def test_nothing_written_on_an_activity_line_acts_as_anything_but_a_name(repository: Path, line: str) -> None:
    said = commit(repository, f"work\n\nActivity: {line}")
    assert said != "accepted" and "commit refused: there is no activity" in said


def test_a_name_a_commit_holds_stays_however_the_row_is_set(repository: Path) -> None:
    """A status can be set back by hand, so the refusal reads git instead: a commit message cannot be undone."""
    assert main(["rename", "activities/idea", "notion", "--root", str(repository)]) == 0
    git(repository, "add", "-A")
    assert commit(repository, "work\n\nActivity: describe-end-state") == "accepted"
    for verb in (["rename", "activities/describe-end-state", "later"], ["remove", "activities/describe-end-state"]):
        assert main([*verb, "--root", str(repository)]) == 1
    assert main(["set", "activities/describe-end-state", "status=open", "--root", str(repository)]) == 0
    assert main(["rename", "activities/describe-end-state", "later", "--root", str(repository)]) == 1
    assert (repository / "db/activities/describe-end-state.md").is_file()
