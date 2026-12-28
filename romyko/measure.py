"""Throughput paired with stability, over the row history, so neither can be bought with the other.

What is not here, and why. Time to restore: nothing records when a wrong decision was spotted, only
when it was replaced. Rework rate: the rows cannot tell work that redid what was called done from
work that deliberately extended a part already closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import sqrt
from statistics import median

from romyko.history import Event

HORIZON = timedelta(days=30)
WEEK = timedelta(days=7)
Z = 1.96


@dataclass(frozen=True)
class Figure:
    measure: str
    unit: str
    sample: int
    value: float | None = None
    low: float | None = None
    high: float | None = None
    censored: int = 0
    note: str = ""


def figures(events: list[Event], now: datetime) -> list[Figure]:
    """Two of throughput, two of stability. The claim is wrong if the second pair does not fall."""
    return [delivery(events, now), lead_time(events), parts_undone(events, now), decisions_undone(events, now)]


def when(events: list[Event], row: str, field: str, value: str = "") -> datetime | None:
    """The first time it happened. A part that closed, opened and closed again counts from the first."""
    return next((e.at for e in events if e.row == row and e.field == field and e.value == value), None)


def rows(events: list[Event], table: str) -> list[str]:
    return sorted({e.row for e in events if e.row.startswith(f"{table}/")})


def closed(events: list[Event], table: str) -> dict[str, datetime]:
    return {row: at for row in rows(events, table) if (at := when(events, row, "status", "closed"))}


def delivery(events: list[Event], now: datetime) -> Figure:
    done = closed(events, "components")
    weeks = (now - min((e.at for e in events), default=now)) / WEEK
    return Figure(
        "parts reaching closed",
        "per week",
        len(done),
        round(len(done) / weeks, 2) if weeks >= 1 else None,
        note=(
            f"only {round(weeks * 7, 1)} days of history; a weekly rate would be invented"
            if weeks < 1
            else "each part counted the first time it closed"
        ),
    )


def lead_time(events: list[Event]) -> Figure:
    """Open to closed. A row written as closed in one edit has no span and is counted as censored."""
    work = rows(events, "activities")
    spans = [
        (shut - started).total_seconds() / 86400
        for row in work
        if (shut := when(events, row, "status", "closed"))
        if (started := opening(events, row))
        if started < shut
    ]
    rest = len(work) - len(spans)
    return Figure(
        "lead time, open to closed",
        "days",
        len(spans),
        round(median(spans), 2) if spans else None,
        censored=rest,
        note=f"{rest} are still open, or were written as closed in one step" if rest else "",
    )


def opening(events: list[Event], row: str) -> datetime | None:
    return min([at for status in ("open", "active") if (at := when(events, row, "status", status))], default=None)


def parts_undone(events: list[Event], now: datetime) -> Figure:
    """A part that stopped standing within a month of closing was called done too early."""
    done = closed(events, "components")
    mature = {row: at for row, at in done.items() if now - at >= HORIZON}
    undone = [row for row, at in mature.items() if left(events, row, at)]
    return share("parts undone", len(undone), len(mature), len(done) - len(mature))


def left(events: list[Event], row: str, since: datetime) -> bool:
    after = [e for e in events if e.row == row and since < e.at < since + HORIZON]
    return any(e.field in ("removed", "dropped") or (e.field == "status" and e.value != "closed") for e in after)


def decisions_undone(events: list[Event], now: datetime) -> Figure:
    """A rule dropped within a month of being settled was settled on too little."""
    settled = closed(events, "decisions")
    mature = {row: at for row, at in settled.items() if now - at >= HORIZON}
    undone = [row for row, at in mature.items() if left(events, row, at)]
    return share("decisions undone", len(undone), len(mature), len(settled) - len(mature))


def share(measure: str, hits: int, sample: int, censored: int = 0) -> Figure:
    """A share out of a handful of rows is mostly noise, so the interval goes with it."""
    low, high = wilson(hits, sample)
    return Figure(
        measure,
        "share",
        sample,
        round(hits / sample, 3) if sample else None,
        low,
        high,
        censored,
        note=f"{censored} have not had {HORIZON.days} days yet" if censored else "",
    )


def wilson(hits: int, sample: int) -> tuple[float | None, float | None]:
    if not sample:
        return None, None
    middle = (hits + Z * Z / 2) / (sample + Z * Z)
    spread = Z / (sample + Z * Z) * sqrt(hits * (sample - hits) / sample + Z * Z / 4)
    return round(middle - spread, 3), round(middle + spread, 3)


def report(found: list[Figure]) -> str:
    return "\n".join(line for figure in found for line in describe(figure))


def describe(figure: Figure) -> list[str]:
    said = "no history yet" if figure.value is None else f"{figure.value:g} {figure.unit}"
    interval = f"  [{figure.low:g} to {figure.high:g}]" if figure.low is not None and figure.high is not None else ""
    return [
        f"{figure.measure}: {said}{interval}",
        f"    from {figure.sample}" + (f", {figure.censored} too young to count" if figure.censored else ""),
        *([f"    {figure.note}"] if figure.note else []),
    ]
