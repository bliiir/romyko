from __future__ import annotations

from datetime import datetime, timedelta

from romyko import measure
from romyko.history import Event

NOW = datetime.fromisoformat("2026-12-28T12:00:00+00:00")


def at(days_ago: float) -> datetime:
    return NOW - timedelta(days=days_ago)


def closed(row: str, days_ago: float) -> list[Event]:
    return [Event(at(days_ago), row, "added"), Event(at(days_ago), row, "status", "closed")]


def figure(found: list[measure.Figure], measured: str) -> measure.Figure:
    return next(f for f in found if f.measure == measured)


def test_with_no_history_every_figure_says_so_rather_than_showing_a_number() -> None:
    found = measure.figures([], NOW)
    assert [f.value for f in found] == [None, None, None, None]
    assert all(f.sample == 0 for f in found)
    assert "a weekly rate would be invented" in figure(found, "parts reaching closed").note


def test_parts_reaching_closed_is_a_rate_only_once_there_is_a_week_of_history() -> None:
    week = measure.figures([*closed("components/a", 8), *closed("components/b", 1)], NOW)
    assert figure(week, "parts reaching closed").value == 1.75
    day = measure.figures([*closed("components/a", 0.5)], NOW)
    assert figure(day, "parts reaching closed").value is None


def test_lead_time_is_the_median_span_from_open_to_closed() -> None:
    events = [
        Event(at(10), "activities/a", "status", "open"),
        Event(at(8), "activities/a", "status", "closed"),
        Event(at(10), "activities/b", "status", "open"),
        Event(at(6), "activities/b", "status", "closed"),
        Event(at(3), "activities/c", "status", "open"),
    ]
    found = figure(measure.figures(events, NOW), "lead time, open to closed")
    assert found.value == 3.0 and found.sample == 2
    assert found.censored == 1 and "still open" in found.note


def test_a_part_that_stopped_standing_within_a_month_counts_as_undone() -> None:
    events = [
        *closed("components/kept", 40),
        *closed("components/undone", 40),
        Event(at(35), "components/undone", "status", "active"),
        *closed("components/young", 5),
    ]
    found = figure(measure.figures(events, NOW), "parts undone")
    assert found.sample == 2 and found.value == 0.5
    assert found.censored == 1 and "have not had 30 days yet" in found.note
    assert found.low is not None and found.high is not None and found.low < 0.5 < found.high


def test_a_decision_dropped_within_a_month_counts_as_redecided() -> None:
    events = [*closed("decisions/d", 40), Event(at(20), "decisions/d", "dropped")]
    assert figure(measure.figures(events, NOW), "decisions undone").value == 1.0


def test_a_part_undone_after_the_month_is_up_is_not_counted_against_it() -> None:
    events = [*closed("components/a", 90), Event(at(10), "components/a", "status", "active")]
    assert figure(measure.figures(events, NOW), "parts undone").value == 0.0


def test_the_interval_on_a_share_widens_as_the_sample_shrinks() -> None:
    narrow = measure.wilson(5, 100)
    wide = measure.wilson(1, 2)
    assert narrow[0] is not None and narrow[1] is not None
    assert wide[0] is not None and wide[1] is not None
    assert narrow[1] - narrow[0] < wide[1] - wide[0]
    assert measure.wilson(0, 0) == (None, None)


def test_the_report_names_every_figure_and_its_sample() -> None:
    said = measure.report(measure.figures([*closed("components/a", 8)], NOW))
    assert "parts reaching closed: 0.88 per week" in said
    assert "    from 1" in said
    assert said.count("\n") >= 7
