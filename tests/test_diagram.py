from __future__ import annotations

from pathlib import Path

from romyko.__main__ import main
from romyko.diagram import Mermaid
from romyko.source import MdqlSource


def test_editing_a_row_makes_the_diagram_stale_until_it_is_redrawn(own: Path) -> None:
    assert main(["check", "--root", str(own)]) == 0
    row = own / "db/components/checker.md"
    row.write_text(row.read_text().replace('title: "Checker"', 'title: "Inspector"'))
    assert main(["check", "--root", str(own)]) == 1
    assert main(["diagram", "--root", str(own)]) == 0
    assert main(["check", "--root", str(own)]) == 0
    assert "Inspector" in (own / "diagrams/architecture.md").read_text()


def test_one_chart_shows_every_part_that_is_not_dropped_coloured_by_its_status(started: Path) -> None:
    drawn = Mermaid(MdqlSource(started / "db").project()).render()
    assert drawn.count("```mermaid") == 1
    assert "c_example_service" in drawn and "c_control_db" in drawn
    assert "c_example_service[" in drawn and ":::open" in drawn and ":::closed" in drawn


def test_a_group_is_drawn_around_its_parts(started: Path) -> None:
    lines = Mermaid(MdqlSource(started / "db").project()).render().splitlines()
    opened = lines.index('    subgraph c_control["Control<br/>control"]')
    assert lines[opened + 1].startswith("      c_")
    assert any("-->|writes|" in line for line in lines)
