"""Every part of the end state as Mermaid, coloured by status, which GitHub draws without any tooling."""

from __future__ import annotations

from romyko.model import STATUSES, Project, Row

COLOURS = {"proposed": "#a0aec0", "open": "#4a5568", "active": "#b7791f", "blocked": "#c53030", "closed": "#2f855a"}
SHAPES = {"actor": '(["{}"])', "external": '[/"{}"/]', "table": '[("{}")]', "document": '[["{}"]]'}
ARROWS = {"reads": "-.->", "runs": "-.->"}


def node(id: str) -> str:
    return "c_" + id.split("/")[-1].removesuffix(".md").replace("-", "_")


def label(row: Row) -> str:
    return f"{row.title.replace('"', "'")}<br/>{row.name}"


class Mermaid:
    def __init__(self, project: Project) -> None:
        self.project = project

    def render(self) -> str:
        """One chart. A second one over the same parts in the same colours would be the same chart."""
        return "\n".join(
            [
                "<!-- Generated from db/ by `romyko diagram`. Do not edit. -->",
                "",
                "# Architecture",
                "",
                "Every part of the end state. Colour is status: "
                + ", ".join(f"{s} {COLOURS[s]}" for s in STATUSES)
                + ". What stands is the closed ones, and any other state is a query.",
                "",
                *self.chart({c.id for c in self.project.end_state()}),
                "",
            ]
        )

    def chart(self, shown: set[str]) -> list[str]:
        links = [link for id in sorted(shown) for link in self.project.rows[id].links if link.target in shown]
        return [
            "```mermaid",
            "flowchart LR",
            *(line for c in self.project.parts(None) if c.id in shown for line in self.element(c, shown, 1)),
            *(
                f"  {node(link.source)} {ARROWS.get(link.kind, '-->')}|{link.kind}| {node(link.target)}"
                for link in links
            ),
            *(f"  classDef {s} fill:{COLOURS[s]},stroke:{COLOURS[s]},color:#fff" for s in STATUSES),
            "```",
        ]

    def element(self, row: Row, shown: set[str], depth: int) -> list[str]:
        pad = "  " * depth
        parts = [c for c in self.project.parts(row.id) if c.id in shown]
        if row.kind == "group":
            return [
                f'{pad}subgraph {node(row.id)}["{label(row)}"]',
                *(line for part in parts for line in self.element(part, shown, depth + 1)),
                f"{pad}end",
            ]
        return [f"{pad}{node(row.id)}{SHAPES.get(row.kind or '', '["{}"]').format(label(row))}:::{row.status}"]
