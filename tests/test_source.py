from __future__ import annotations

from pathlib import Path

from romyko import rules, scaffold
from romyko.source import MdqlSource

from .conftest import ROOT


def test_a_row_is_known_by_its_table_and_file_and_carries_its_sections() -> None:
    project = MdqlSource(ROOT / "db").project()
    checker = project.rows["components/checker.md"]
    assert (checker.table, checker.name, checker.kind, checker.status) == ("components", "checker", "process", "closed")
    assert checker.section("Purpose").startswith("Refuses what MDQL cannot")
    assert "components/framework.md" in checker.downstream
    assert project.group_of(checker) == "components/framework.md"


def test_what_a_component_acts_on_is_loaded_as_links() -> None:
    loader = MdqlSource(ROOT / "db").project().rows["components/loader.md"]
    assert {(link.kind, link.target) for link in loader.links} == {
        ("reads", "components/project-db.md"),
        ("reads", "components/own-db.md"),
        ("calls", "components/mdql.md"),
    }


def test_a_table_the_project_adds_is_loaded_and_checked_like_the_rest(started: Path) -> None:
    folder = started / "db/risks"
    folder.mkdir()
    (folder / "_mdql.md").write_text(scaffold.schema("goals").replace("table: goals", "table: risks"))
    (folder / "late.md").write_text(
        '---\ntitle: "Late"\nstatus: "open"\nupstream:\n  - components/nowhere.md\n---\n\n'
        "## Outcome\n\nx\n\n## Measure\n\ny\n"
    )
    project = MdqlSource(started / "db").project()
    assert "risks/late.md" in project.rows
    assert rules.problems(project) == ["risks/late.md: components/nowhere.md does not exist"]


def test_a_table_without_titles_is_reported_and_not_a_crash(started: Path) -> None:
    folder = started / "db/risks"
    folder.mkdir()
    schema = scaffold.schema("goals").replace("table: goals", "table: risks")
    (folder / "_mdql.md").write_text(schema.replace("  title:\n    type: string\n    required: true\n", ""))
    (folder / "late.md").write_text('---\nstatus: "open"\n---\n\n## Outcome\n\nx\n\n## Measure\n\ny\n')
    project = MdqlSource(started / "db").project()
    assert project.rows["risks/late.md"].title == "late"
    assert rules.problems(project) == ["risks: the schema has no title field"]
