from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from romyko.__main__ import main
from romyko.source import MdqlSource

from .conftest import ROOT


def test_this_repository_passes_its_own_check() -> None:
    assert main(["check", "--root", str(ROOT)]) == 0


def test_rows_that_break_a_rule_fail_the_check_with_the_reason(own: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (own / "db/activities/build-v0-1.md").unlink()
    assert main(["check", "--root", str(own)]) == 1
    assert "activities/build-v0-1.md does not exist" in capsys.readouterr().err


def test_rows_that_break_a_rule_can_still_be_read(own: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (own / "db/activities/build-v0-1.md").unlink()
    assert main(["status", "--root", str(own)]) == 0
    said = capsys.readouterr()
    assert "Needs the founder:" in said.out and "problems, see `romyko check`" in said.err


@pytest.mark.parametrize("command", ["status", "rules", "diagram", "check"])
def test_a_row_that_does_not_fit_its_schema_is_named_by_every_command(
    own: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    row = own / "db/components/checker.md"
    row.write_text(row.read_text().replace('kind: "process"', 'kind: "proces"'))
    assert main([command, "--root", str(own)]) == 1
    assert "components/checker.md" in capsys.readouterr().err


def test_brief_takes_a_row_with_or_without_its_ending(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["brief", "components/checker", "--root", str(ROOT)]) == 0
    assert "closed-needs-a-proof: A part is closed only when a test proves it works." in capsys.readouterr().out
    assert main(["brief", "components/nothing", "--root", str(ROOT)]) == 1
    assert main(["brief", "--root", str(ROOT)]) == 1
    assert main(["brief", "components/checker", "components/loader", "--root", str(ROOT)]) == 1


def test_rules_prints_every_decision_in_force(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["rules", "--root", str(ROOT)]) == 0
    said = capsys.readouterr().out
    in_force = MdqlSource(ROOT / "db").project().in_force()
    assert len(said.splitlines()) == len(in_force)
    assert "never-expose-keys: Never print, copy or commit a key or password." in said


def test_status_as_json_is_data(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["status", "--json", "--root", str(ROOT)]) == 0
    assert "needs_founder" in json.loads(capsys.readouterr().out)


def test_a_command_works_from_any_folder_inside_the_repository(started: Path) -> None:
    done = subprocess.run(["romyko", "status"], cwd=started / "db/goals", capture_output=True, text=True)
    assert done.returncode == 0 and "Needs the founder:" in done.stdout


def test_outside_a_romyko_the_command_says_how_to_start_one(tmp_path: Path) -> None:
    done = subprocess.run(["romyko", "status"], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 1 and "romyko init" in done.stderr


def test_any_other_question_goes_to_mdql(started: Path) -> None:
    done = subprocess.run(
        ["romyko", "query", "SELECT path FROM current_state", "--format", "csv"],
        cwd=started,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0 and "control-db.md" in done.stdout and "example-service.md" not in done.stdout


@pytest.mark.parametrize("command", ["status", "rules", "check", "prove", "diagram"])
def test_a_command_that_takes_no_rows_says_so_when_given_one(command: str) -> None:
    assert main([command, "extra", "--root", str(ROOT)]) == 1


def test_a_row_still_as_new_wrote_it_fails_the_check(started: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["new", "goals", "fast", "Fast", "--root", str(started)]) == 0
    assert main(["check", "--root", str(started)]) == 1
    assert "goals/fast.md: Outcome still says Replace me." in capsys.readouterr().err
