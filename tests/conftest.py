from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from romyko import scaffold
from romyko.model import STATUSES, Project, Row, Table

ROOT = Path(__file__).resolve().parents[1]
FIELDS = frozenset({"title", "status", "upstream", "downstream"})


def project(*rows: Row) -> Project:
    tables = {r.table: Table(r.table, FIELDS, STATUSES) for r in rows}
    return Project(rows={r.id: r for r in rows}, tables=tables)


def git(folder: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Without the caller's GIT_ variables, which would point at the real repository inside a hook."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    return subprocess.run(["git", *identity, *arguments], cwd=folder, env=clean, capture_output=True, text=True)


@pytest.fixture
def started(tmp_path: Path) -> Path:
    """An empty repository after `romyko init`."""
    git(tmp_path, "init", "-q")
    scaffold.init(tmp_path, "demo")
    return tmp_path


@pytest.fixture
def own(tmp_path: Path) -> Path:
    """A copy of this repository's control plane that a test may break."""
    shutil.copytree(ROOT / "db", tmp_path / "db")
    shutil.copytree(ROOT / "diagrams", tmp_path / "diagrams")
    return tmp_path


def fill(row: Path) -> None:
    """What an agent does after `romyko new`: says something where the row still says Replace me."""
    row.write_text(row.read_text().replace("Replace me.", "Said."))
