from __future__ import annotations

from pathlib import Path

import pytest

from romyko.model import SHARED, STATUSES
from romyko.source import InvalidDatabase, MdqlSource

from .conftest import ROOT


def test_every_table_has_the_same_status_and_links() -> None:
    tables = MdqlSource(ROOT / "db").project().tables
    assert set(tables) == {"components", "goals", "activities", "decisions", "minutes"}
    assert all(set(SHARED) <= t.fields and t.statuses == STATUSES for t in tables.values())


def test_a_status_outside_the_shared_ones_is_refused(own: Path) -> None:
    row = own / "db/components/checker.md"
    row.write_text(row.read_text().replace('status: "closed"', 'status: "live"'))
    with pytest.raises(InvalidDatabase, match="live"):
        MdqlSource(own / "db").project()


def test_a_field_the_schema_does_not_name_is_refused(own: Path) -> None:
    row = own / "db/goals/safe-with-llms.md"
    row.write_text(row.read_text().replace("---\n\n## Outcome", 'parent: "x"\n---\n\n## Outcome'))
    with pytest.raises(InvalidDatabase, match="parent"):
        MdqlSource(own / "db").project()


def test_every_test_file_is_some_parts_proof() -> None:
    """`make check` does not run pytest. A test file no proof names would never run at all."""
    project = MdqlSource(ROOT / "db").project()
    named = " ".join(c.proof or "" for c in project.of("components"))
    missing = [f.name for f in sorted((ROOT / "tests").glob("test_*.py")) if f.name not in named]
    assert missing == []
