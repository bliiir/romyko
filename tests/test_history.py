from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from romyko import history
from romyko.__main__ import main

from .conftest import git

LOG = """\
C2026-12-01T10:00:00+00:00
--- /dev/null
+++ b/db/components/api.md
+title: "API"
+status: "open"
C2026-12-05T10:00:00+00:00
--- a/db/components/api.md
+++ b/db/components/api.md
-status: "open"
+status: "closed"
C2026-12-09T10:00:00+00:00
--- a/db/components/api.md
+++ /dev/null
-title: "API"
"""


def test_a_row_arriving_changing_status_and_going_is_read_from_the_log() -> None:
    found = history.events(LOG)
    assert [(e.at.date().isoformat(), e.row, e.field, e.value) for e in found] == [
        ("2026-12-01", "components/api", "added", ""),
        ("2026-12-01", "components/api", "status", "open"),
        ("2026-12-05", "components/api", "status", "closed"),
        ("2026-12-09", "components/api", "removed", ""),
    ]


def test_the_state_on_a_day_is_what_stood_at_the_end_of_it() -> None:
    found = history.events(LOG)
    assert history.closed_on(found, date(2026, 12, 4)) == []
    assert history.closed_on(found, date(2026, 12, 5)) == ["components/api"]
    assert history.closed_on(found, date(2026, 12, 8)) == ["components/api"]
    assert history.closed_on(found, date(2026, 12, 9)) == []
    assert history.state(found, date(2026, 12, 9)) == {}


def test_a_schema_file_is_not_a_row() -> None:
    log = 'C2026-12-01T10:00:00+00:00\n--- /dev/null\n+++ b/db/goals/_mdql.md\n+status: "open"\n'
    assert history.events(log) == []


def test_the_dropped_section_arriving_is_the_row_being_undone() -> None:
    log = (
        "C2026-12-01T10:00:00+00:00\n--- a/db/decisions/d.md\n+++ b/db/decisions/d.md\n"
        "+## Dropped\n+\n+Replaced by e.\n"
    )
    assert [(e.field, e.value) for e in history.events(log)] == [("dropped", "")]


def test_a_repository_with_no_commits_has_no_history_and_says_so(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    assert history.history(tmp_path) == []


def test_the_history_is_read_from_real_commits(started: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git(started, "add", "-A")
    git(started, "commit", "-q", "--no-verify", "-m", "start\n\nActivity: set-up-control-plane")
    found = history.history(started)
    assert "components/control-db" in {e.row for e in found}
    assert "components/control-db" in history.closed_on(found, datetime.now().astimezone().date())
    assert main(["state", "--root", str(started)]) == 0
    assert "components/control-db" in capsys.readouterr().out
