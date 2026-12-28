from __future__ import annotations

import re
from pathlib import Path

from romyko.__main__ import READS, WRITES
from romyko.model import STATUSES

from .conftest import ROOT

COMMANDS = {*READS, *WRITES, "query"}


def test_the_guide_reaches_every_agent_and_its_commands_exist() -> None:
    guide = (ROOT / "AGENTS.md").read_text()
    named = set(re.findall(r"`romyko (\w+)", guide))
    assert (ROOT / "CLAUDE.md").is_symlink()
    assert (ROOT / "CLAUDE.md").resolve() == ROOT / "AGENTS.md"
    assert named and named <= COMMANDS


def test_the_guide_sends_the_reader_to_the_decisions_and_holds_no_rules() -> None:
    guide = (ROOT / "AGENTS.md").read_text()
    assert "db/decisions/" in guide
    assert len(guide.splitlines()) <= 40


def test_the_decision_names_exactly_the_statuses_a_row_may_have(started: Path) -> None:
    decision = (started / "db/decisions/one-status-everywhere.md").read_text()
    listed = re.search(r"the same status: ([a-z, ]+ or [a-z]+)\.", decision)
    assert listed is not None
    assert tuple(re.split(r", | or ", listed[1])) == STATUSES


def test_the_readme_names_only_commands_that_exist() -> None:
    named = set(re.findall(r"`romyko (\w+)", (ROOT / "README.md").read_text()))
    assert named and named <= COMMANDS
