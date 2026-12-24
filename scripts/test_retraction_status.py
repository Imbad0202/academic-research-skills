"""Hermetic acceptance matrix for #651 retraction status."""
from __future__ import annotations

import copy
import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import bibliographic_integrity_signals as carrier  # noqa: E402
import openalex_client  # noqa: E402
import retraction_status as status  # noqa: E402


NOW = "2026-08-08T00:00:00Z"
STALE_AFTER = "2026-09-07T00:00:00Z"
DOI = "10.1234/original.1"


def _entry(**updates: object) -> dict:
    value = {
        "citation_key": "smith2024",
        "doi": DOI,
        "title": "A Study",
        "source_pointer": f"https://doi.org/{DOI}",
        "source_acquisition_date": "2026-01-15T00:00:00Z",
    }
    value.update(updates)
    return value


def _oa(retracted: bool) -> dict:
    return {
        "status": "checked",
        "record": {
            "id": "https://openalex.org/W1",
            "doi": f"https://doi.org/{DOI}",
            "title": "A Study",
            "is_retracted": retracted,
        },
    }


def _event(kind: str, date: str | None = "2026-06-01T00:00:00Z") -> dict:
    value = {
        "DOI": "10.1234/notice.1",
        "type": kind,
        "source": "retraction-watch",
        "record-id": 42,
    }
    if date is not None:
        value["updated"] = {"date-time": date}
    return value


def _cr(*events: dict) -> dict:
    return {
        "status": "checked",
        "records": [{"DOI": DOI, "title": ["A Study"], "updated-by": list(events)}],
    }


def _resolve(
    *,
    entry: dict | None = None,
    openalex: dict | None = None,
    crossref: dict | None = None,
    **kwargs: object,
) -> dict:
    return status.resolve_retraction_signal(
        entry or _entry(),
        openalex=openalex or _oa(True),
        crossref=crossref or _cr(_event("retraction")),
        checked_at=NOW,
        recorded_at=NOW,
        stale_after=STALE_AFTER,
        **kwargs,
    )


def test_openalex_select_retains_retraction_field_without_another_request() -> None:
    assert "is_retracted" in openalex_client._FIELDS.split(",")


def test_retracted_resolvers_agree_and_row_is_strict_eligible() -> None:
    signal = _resolve()
    context = signal["retraction_context"]
    assert signal["schema_version"].endswith("/1.1")
    assert signal["finding"] == "detected"
    assert context["effective_status"] == "retracted"
    assert context["resolver_agreement"] == "agree"
    assert signal["terminal_policy"]["eligible"] is True
    assert not carrier.validation_errors(signal)


def test_both_clean_is_not_detected() -> None:
    signal = _resolve(openalex=_oa(False), crossref=_cr())
    assert signal["finding"] == "not_detected"
    assert signal["retraction_context"]["effective_status"] == "not_retracted"
    assert signal["terminal_policy"]["eligible"] is False


def test_crossref_updated_by_is_parsed_on_original() -> None:
    signal = _resolve(openalex={"status": "degraded"})
    crossref = signal["retraction_context"]["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["events"][0]["direction"] == "updated-by"


def test_crossref_update_to_is_parsed_from_notice() -> None:
    notice = {
        "DOI": "10.1234/notice.1",
        "update-to": [{
            "DOI": DOI,
            "type": "retraction",
            "source": "publisher",
            "updated": {"date-time": "2026-06-01T00:00:00Z"},
        }],
    }
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref={"status": "checked", "records": [notice]},
    )
    observation = signal["retraction_context"]["resolver_observations"][1]
    assert observation["verdict"] == "retracted"
    assert observation["events"][0]["direction"] == "update-to"


def test_nested_relation_updated_by_is_supported() -> None:
    record = {"DOI": DOI, "relation": {"updated-by": [_event("retraction")]}}
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref={"status": "checked", "records": [record]},
    )
    assert signal["retraction_context"]["effective_status"] == "retracted"


def test_later_reinstatement_wins() -> None:
    signal = _resolve(
        openalex=_oa(False),
        crossref=_cr(
            _event("retraction", "2026-05-01T00:00:00Z"),
            _event("reinstatement", "2026-07-01T00:00:00Z"),
        ),
    )
    assert signal["retraction_context"]["effective_status"] == "reinstated"
    assert signal["finding"] == "not_detected"
    assert status.evaluate_retraction_policy(signal, "strict") is None


@pytest.mark.parametrize(
    ("first", "second"),
    [("retraction", "reinstatement"), ("reinstatement", "retraction")],
)
def test_conflicting_latest_crossref_events_are_disputed(first: str, second: str) -> None:
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(_event(first), _event(second)),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "disputed"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "disputed"
    assert signal["finding"] == "unresolved"


def test_earlier_crossref_conflict_is_superseded_by_later_reinstatement() -> None:
    earlier = "2026-06-01T08:00:00Z"
    later = "2026-06-01T09:00:00Z"
    # Each notice has its own DOI, so the 09:00 reinstatement is a later notice.
    retraction = _event("retraction", earlier)
    retraction["DOI"] = "10.1234/retraction"
    same_time = _event("reinstatement", earlier)
    same_time["DOI"] = "10.1234/reinstatement.early"
    same_time["record-id"] = 43
    afterwards = _event("reinstatement", later)
    afterwards["DOI"] = "10.1234/reinstatement.later"
    afterwards["record-id"] = 44
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(retraction, same_time, afterwards),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "reinstated"
    assert crossref["event_date"] == later
    assert context["effective_status"] == "reinstated"


def test_two_latest_crossref_reinstatements_are_reinstated() -> None:
    latest = "2026-06-01T09:00:00Z"
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(
            _event("reinstatement", latest),
            {**_event("reinstatement", latest), "record-id": 43},
        ),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert len(crossref["events"]) == 2
    assert crossref["verdict"] == "reinstated"
    assert context["effective_status"] == "reinstated"


def _date_parts_event(kind: str, parts: list[int]) -> dict:
    event = _event(kind, None)
    event["updated"] = {"date-parts": [parts]}
    return event


def _assert_disputed_crossref(signal: dict) -> None:
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "disputed"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "disputed"
    assert signal["finding"] == "unresolved"


@pytest.mark.parametrize(
    ("parts_a", "stamp_b"),
    [
        ([2024], [2024, 2]),
        ([2024], [2024, 2, 10]),
        ([2024, 2], [2024, 2, 10]),
        ([2024, 2, 10], "2024-02-10T15:00:00Z"),
    ],
    ids=["year-vs-year-month", "year-vs-full-date", "year-month-vs-full-date", "full-date-vs-date-time"],
)
@pytest.mark.parametrize(
    ("kind_a", "kind_b"),
    [("retraction", "reinstatement"), ("reinstatement", "retraction")],
    ids=["a-retraction-b-reinstatement", "a-reinstatement-b-retraction"],
)
@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_overlapping_crossref_date_precisions_are_disputed(
    parts_a: list[int],
    stamp_b: list[int] | str,
    kind_a: str,
    kind_b: str,
    reverse_order: bool,
) -> None:
    notice_a = _date_parts_event(kind_a, parts_a)
    if isinstance(stamp_b, str):
        notice_b = _event(kind_b, stamp_b)
    else:
        notice_b = _date_parts_event(kind_b, stamp_b)
    notices = [notice_b, notice_a] if reverse_order else [notice_a, notice_b]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize(
    ("parts_a", "parts_b", "event_date"),
    [
        ([2024], [2025, 1, 1], "2025-01-01T00:00:00Z"),
        ([2024, 2], [2024, 3, 1], "2024-03-01T00:00:00Z"),
        ([2024, 12, 31], [2025], None),
    ],
    ids=["different-years", "different-months", "finer-date-earlier"],
)
@pytest.mark.parametrize(
    ("kind_a", "kind_b"),
    [("retraction", "reinstatement"), ("reinstatement", "retraction")],
    ids=["a-retraction-b-reinstatement", "a-reinstatement-b-retraction"],
)
def test_separable_crossref_date_precisions_keep_the_later_notice(
    parts_a: list[int],
    parts_b: list[int],
    event_date: str | None,
    kind_a: str,
    kind_b: str,
) -> None:
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(_date_parts_event(kind_a, parts_a), _date_parts_event(kind_b, parts_b)),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    verdict = "reinstated" if kind_b == "reinstatement" else "retracted"
    assert crossref["verdict"] == verdict
    assert crossref["event_date"] == event_date
    assert context["effective_status"] == verdict


def test_date_only_timestamp_is_a_full_date() -> None:
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(_event("retraction", "2024-02-10")))
    crossref = signal["retraction_context"]["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-02-10T00:00:00Z"


@pytest.mark.parametrize(
    ("stamp", "expected"),
    [
        ("2024-02-10 15:00:00Z", "2024-02-10T15:00:00Z"),
        ("2024-02-10T15:00:00", None),
        ("2024-02-10T15:00Z", None),
        ("2024-02-10 15:00:00.125+02:30", "2024-02-10T15:00:00.125+02:30"),
    ],
)
def test_crossref_notice_date_time_in_signal(stamp: str, expected: str | None) -> None:
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(_event("retraction", stamp)))
    assert not carrier.validation_errors(signal)
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == context["effective_status"] == "retracted"
    assert crossref["events"][0]["date"] == expected
    assert crossref["event_date"] == context["retraction_event_date"] == expected
    assert context["timing_vs_acquisition"] == ("before_acquisition" if expected else "not_decidable")


@pytest.mark.parametrize("stamp", ["2024-02-10T15:00:00", "2024-02-10T15:00Z"])
def test_incomplete_timestamp_cannot_order_opposing_notices(stamp: str) -> None:
    retraction = _event("retraction", stamp)
    reinstatement = _event("reinstatement", "2024-02-10T15:00:30Z")
    reinstatement["DOI"] = "10.1234/reinstatement"
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(retraction, reinstatement))
    _assert_disputed_crossref(signal)


def test_full_date_parts_win_over_a_date_only_timestamp() -> None:
    event = _date_parts_event("retraction", [2024, 2, 10])
    event["updated"]["date-time"] = "2024-02-11"
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(event))
    crossref = signal["retraction_context"]["resolver_observations"][1]
    assert crossref["event_date"] == "2024-02-10T00:00:00Z"


@pytest.mark.parametrize("stamp", ["20240210", "2024-W06"], ids=["basic-format", "week-date"])
def test_only_a_calendar_date_names_a_day(stamp: str) -> None:
    assert not status._names_only_a_day(stamp)
    assert status._names_only_a_day("2024-02-10")


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_date_only_timestamp_overlaps_a_timestamp_on_the_same_day(reverse_order: bool) -> None:
    # "2024-02-10" names the whole day, so it is not known to precede 15:00.
    retraction = _event("retraction", "2024-02-10")
    reinstatement = _event("reinstatement", "2024-02-10T15:00:00Z")
    notices = [reinstatement, retraction] if reverse_order else [retraction, reinstatement]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    _assert_disputed_crossref(signal)


def test_same_notice_at_year_and_day_precision_remains_disputed() -> None:
    year_only = _date_parts_event("retraction", [2024])
    february = _date_parts_event("retraction", [2024, 2, 10])
    june = {
        **_date_parts_event("reinstatement", [2024, 6, 1]),
        "DOI": "10.1234/reinstatement",
        "record-id": 43,
    }
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(year_only, february, june),
    )
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize(
    ("reinstatement_parts", "disputed"),
    [
        ([2024, 6, 1], True),
        ([2025, 1, 1], False),
    ],
    ids=["same-year-reinstatement", "later-year-reinstatement"],
)
def test_coarser_retraction_is_not_ordered_by_a_finer_retraction(
    reinstatement_parts: list[int],
    disputed: bool,
) -> None:
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(
            _date_parts_event("retraction", [2024]),
            {
                **_date_parts_event("retraction", [2024, 2, 10]),
                "DOI": "10.1234/notice.2",
                "record-id": 43,
            },
            _date_parts_event("reinstatement", reinstatement_parts),
        ),
    )
    if disputed:
        _assert_disputed_crossref(signal)
        return
    context = signal["retraction_context"]
    assert context["resolver_observations"][1]["verdict"] == "reinstated"
    assert context["effective_status"] == "reinstated"


def test_leading_padded_duplicate_does_not_hide_year_only_overlap() -> None:
    january = _date_parts_event("retraction", [2024, 1, 1])
    year_only = _date_parts_event("retraction", [2024])
    for event in (january, year_only):
        del event["DOI"]
        del event["record-id"]
    june = {
        **_date_parts_event("reinstatement", [2024, 6, 1]),
        "DOI": "10.1234/reinstatement",
        "record-id": 43,
    }
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(january, year_only, june),
    )
    _assert_disputed_crossref(signal)


def _dated_notice(
    kind: str,
    parts: list[int],
    doi: str,
    record_id: int,
    *,
    stamp: str | None = None,
) -> dict:
    event = _date_parts_event(kind, parts)
    event["DOI"] = doi
    event["record-id"] = record_id
    if stamp is not None:
        event["updated"]["date-time"] = stamp
    return event


@pytest.mark.parametrize(
    ("parts", "kind"),
    [
        ([2024], "retraction"),
        ([2024], "reinstatement"),
        ([2024, 2], "retraction"),
        ([2024, 2], "reinstatement"),
    ],
)
def test_coarse_latest_crossref_date_is_not_published(parts: list[int], kind: str) -> None:
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(_date_parts_event(kind, parts)),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    verdict = "reinstated" if kind == "reinstatement" else "retracted"
    assert crossref["verdict"] == verdict
    assert crossref["event_date"] is None
    assert context["effective_status"] == verdict
    assert context["retraction_event_date"] is None
    assert signal["finding"] == ("not_detected" if kind == "reinstatement" else "detected")


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_distinct_same_kind_notices_do_not_publish_the_finer_date(reverse_order: bool) -> None:
    year_only = _dated_notice("retraction", [2024], "10.1234/notice.year", 42)
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/notice.day", 43)
    notices = [february, year_only] if reverse_order else [year_only, february]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_distinct_same_kind_notices_keep_a_later_exact_date(reverse_order: bool) -> None:
    earlier = _dated_notice("retraction", [2023], "10.1234/notice.year", 42)
    later = _dated_notice("retraction", [2024, 2, 10], "10.1234/notice.day", 43)
    notices = [later, earlier] if reverse_order else [earlier, later]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-02-10T00:00:00Z"
    assert context["retraction_event_date"] == "2024-02-10T00:00:00Z"


@pytest.mark.parametrize(
    ("parts", "stamp", "reinstatement_parts"),
    [
        ([2024], "2024-01-01T00:00:00Z", [2024, 6, 1]),
        ([2024, 2], "2024-02-01T00:00:00Z", [2024, 2, 15]),
        ([2024], "2024-01-01 00:00:00Z", [2024, 6, 1]),
        ([2024, 2], "2024-02-01 00:00:00Z", [2024, 2, 15]),
    ],
    ids=[
        "year-parts-with-january-timestamp",
        "year-month-parts-with-february-timestamp",
        "year-parts-with-space-separator",
        "year-month-parts-with-space-separator",
    ],
)
@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_partial_date_parts_precede_a_padded_timestamp(
    parts: list[int],
    stamp: str,
    reinstatement_parts: list[int],
    reverse_order: bool,
) -> None:
    retraction = _dated_notice("retraction", parts, "10.1234/retraction", 42, stamp=stamp)
    reinstatement = _dated_notice(
        "reinstatement", reinstatement_parts, "10.1234/reinstatement", 43
    )
    notices = [reinstatement, retraction] if reverse_order else [retraction, reinstatement]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    _assert_disputed_crossref(signal)


def test_invalid_timestamp_does_not_replace_partial_date_parts() -> None:
    event = _date_parts_event("retraction", [2024])
    event["updated"]["date-time"] = "not-a-date"
    signal = _resolve(
        entry=_entry(source_acquisition_date="2025-01-01T00:00:00Z"),
        openalex={"status": "degraded"},
        crossref=_cr(event),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["timing_vs_acquisition"] == "before_acquisition"


@pytest.mark.parametrize(
    "stamp",
    [
        "not-a-date",
        "2024-02-10T15:00:00",
        "2024-02-10T15:00Z",
        "9999-12-31T23:30:00-01:00",
        "0001-01-01T00:30:00+01:00",
        "20240210",
        "2024-W06",
    ],
    ids=[
        "unparseable",
        "missing-offset",
        "missing-seconds",
        "past-year-9999-in-utc",
        "before-year-1-in-utc",
        "basic-format",
        "week-date",
    ],
)
def test_invalid_timestamp_falls_back_to_full_date_parts(stamp: str) -> None:
    event = _date_parts_event("retraction", [2024, 6, 2])
    event["updated"]["date-time"] = stamp
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(event))
    crossref = signal["retraction_context"]["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-06-02T00:00:00Z"


@pytest.mark.parametrize(
    "parts",
    [["not-a-list"], [[2024, True]], [[10**20]]],
    ids=["outer-list-shape", "boolean-month", "overflow-year"],
)
def test_malformed_date_parts_fall_back_to_timestamp(parts: object) -> None:
    event = _event("retraction", "2024-06-02T15:30:00Z")
    event["updated"]["date-parts"] = parts
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(event))
    crossref = signal["retraction_context"]["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-06-02T15:30:00Z"


def test_boolean_date_parts_do_not_override_a_later_timestamp() -> None:
    retraction = _event("retraction", "2024-06-02T12:00:00Z")
    retraction["DOI"] = "10.1234/retraction"
    retraction["updated"]["date-parts"] = [[2024, True]]
    reinstatement = _date_parts_event("reinstatement", [2024, 3, 1])
    reinstatement["DOI"] = "10.1234/reinstatement"
    reinstatement["record-id"] = 43
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(retraction, reinstatement),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-06-02T12:00:00Z"
    assert context["effective_status"] == "retracted"


@pytest.mark.parametrize(
    ("parts", "event_date"),
    [
        ([9999], None),
        ([9999, 12], None),
        ([9999, 12, 31], "9999-12-31T00:00:00Z"),
    ],
    ids=["year-9999", "year-month-9999-12", "full-date-9999-12-31"],
)
def test_year_9999_notice_dates_do_not_abort_resolution(
    parts: list[int], event_date: str | None
) -> None:
    signal = _resolve(
        entry=_entry(source_acquisition_date="2026-01-01T00:00:00Z"),
        openalex={"status": "degraded"},
        crossref=_cr(_date_parts_event("retraction", parts)),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == event_date
    assert context["timing_vs_acquisition"] == "after_acquisition"


@pytest.mark.parametrize("stamp", ["2024-02-10T15:00:00Z", "2024-02-10 15:00:00Z"])
def test_three_part_dates_keep_time_of_day_ordering(stamp: str) -> None:
    morning = _dated_notice(
        "retraction",
        [2024, 2, 10],
        "10.1234/retraction",
        42,
        stamp="2024-02-10T08:00:00Z",
    )
    afternoon = _dated_notice(
        "reinstatement",
        [2024, 2, 10],
        "10.1234/reinstatement",
        43,
        stamp=stamp,
    )
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(morning, afternoon))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "reinstated"
    assert crossref["event_date"] == "2024-02-10T15:00:00Z"
    assert context["effective_status"] == "reinstated"


def test_three_part_date_parts_keep_timestamp_when_the_calendar_day_differs() -> None:
    retraction = _dated_notice(
        "retraction",
        [2024, 2, 10],
        "10.1234/retraction",
        42,
        stamp="2024-06-01T12:00:00Z",
    )
    reinstatement = _dated_notice("reinstatement", [2024, 3, 1], "10.1234/reinstatement", 43)
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(retraction, reinstatement),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-06-01T12:00:00Z"
    assert context["effective_status"] == "retracted"


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_one_retraction_doi_with_conflicting_full_dates_is_disputed(reverse_order: bool) -> None:
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/retraction", 42)
    october = _dated_notice("retraction", [2024, 10, 10], "10.1234/retraction", 43)
    june = _dated_notice("reinstatement", [2024, 6, 1], "10.1234/reinstatement", 44)
    retractions = [october, february] if reverse_order else [february, october]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*retractions, june))
    _assert_disputed_crossref(signal)
    dates = {event["date"] for event in signal["retraction_context"]["resolver_observations"][1]["events"]}
    assert dates == {"2024-02-10T00:00:00Z", "2024-06-01T00:00:00Z", "2024-10-10T00:00:00Z"}


@pytest.mark.parametrize("october_from_update_to", [False, True], ids=["october-updated-by", "october-update-to"])
@pytest.mark.parametrize("notice_record_first", [False, True], ids=["cited-first", "notice-first"])
def test_conflicting_full_dates_from_both_relation_directions_are_disputed(
    october_from_update_to: bool,
    notice_record_first: bool,
) -> None:
    retraction_doi = "10.1234/retraction"
    february_parts = [2024, 2, 10]
    october_parts = [2024, 10, 10]
    if october_from_update_to:
        updated_by_parts, update_to_parts = february_parts, october_parts
        updated_by_record, update_to_record = 42, 43
    else:
        updated_by_parts, update_to_parts = october_parts, february_parts
        updated_by_record, update_to_record = 43, 42
    cited = {
        "DOI": DOI,
        "updated-by": [
            {
                "DOI": retraction_doi,
                "type": "retraction",
                "source": "publisher",
                "record-id": updated_by_record,
                "updated": {"date-parts": [updated_by_parts]},
            },
            {
                "DOI": "10.1234/reinstatement",
                "type": "reinstatement",
                "source": "publisher",
                "record-id": 44,
                "updated": {"date-parts": [[2024, 6, 1]]},
            },
        ],
    }
    notice = {
        "DOI": retraction_doi,
        "update-to": [{
            "DOI": DOI,
            "type": "retraction",
            "source": "crossref",
            "record-id": update_to_record,
            "updated": {"date-parts": [update_to_parts]},
        }],
    }
    records = [notice, cited] if notice_record_first else [cited, notice]
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref={"status": "checked", "records": records},
    )
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_one_retraction_doi_with_two_full_dates_stays_retracted(reverse_order: bool) -> None:
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/retraction", 42)
    october = _dated_notice("retraction", [2024, 10, 10], "10.1234/retraction", 43)
    notices = [october, february] if reverse_order else [february, october]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None


def test_same_retraction_doi_at_year_and_day_precision_keeps_year_timing() -> None:
    year_only = _dated_notice("retraction", [2024], "10.1234/retraction", 42)
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/retraction", 43)
    signal = _resolve(
        entry=_entry(source_acquisition_date="2024-01-15T00:00:00Z"),
        openalex={"status": "degraded"},
        crossref=_cr(year_only, february),
    )
    context = signal["retraction_context"]
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None
    assert context["timing_vs_acquisition"] == "not_decidable"


@pytest.mark.parametrize(
    ("acquired", "timing"),
    [
        ("2024-01-15T00:00:00Z", "after_acquisition"),
        ("2024-03-01T00:00:00Z", "not_decidable"),
        ("2025-01-01T00:00:00Z", "before_acquisition"),
    ],
)
def test_distinct_same_kind_bounds_limit_the_latest_occurrence(acquired: str, timing: str) -> None:
    year_only = _dated_notice("retraction", [2024], "10.1234/notice.year", 42)
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/notice.day", 43)
    signal = _resolve(
        entry=_entry(source_acquisition_date=acquired),
        openalex={"status": "degraded"},
        crossref=_cr(year_only, february),
    )
    context = signal["retraction_context"]
    assert context["retraction_event_date"] is None
    assert context["timing_vs_acquisition"] == timing


def test_distinct_february_and_october_retraction_dois_stay_retracted() -> None:
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/retraction.feb", 42)
    october = _dated_notice("retraction", [2024, 10, 10], "10.1234/retraction.oct", 43)
    june = _dated_notice("reinstatement", [2024, 6, 1], "10.1234/reinstatement", 44)
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(february, october, june))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] == "2024-10-10T00:00:00Z"
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] == "2024-10-10T00:00:00Z"


def test_later_reinstatement_clears_both_full_date_alternatives() -> None:
    february = _dated_notice("retraction", [2024, 2, 10], "10.1234/retraction", 42)
    october = _dated_notice("retraction", [2024, 10, 10], "10.1234/retraction", 43)
    november = _dated_notice("reinstatement", [2024, 11, 1], "10.1234/reinstatement", 44)
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(february, october, november))
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "reinstated"
    assert crossref["event_date"] == "2024-11-01T00:00:00Z"
    assert context["effective_status"] == "reinstated"
    assert context["retraction_event_date"] == "2024-11-01T00:00:00Z"


@pytest.mark.parametrize(
    ("acquired", "timing"),
    [
        ("2026-01-15T00:00:00Z", "after_acquisition"),
        ("2026-06-01T00:00:00Z", "not_decidable"),
        ("2026-07-01T00:00:00Z", "not_decidable"),
    ],
)
def test_undated_same_kind_notice_keeps_a_known_lower_timing_bound(
    acquired: str, timing: str
) -> None:
    dated = _dated_notice("retraction", [2026, 6, 1], "10.1234/retraction.dated", 42)
    undated = _event("retraction", None)
    undated["DOI"] = "10.1234/retraction.undated"
    undated["record-id"] = 43
    signal = _resolve(
        entry=_entry(source_acquisition_date=acquired),
        openalex={"status": "degraded"},
        crossref=_cr(dated, undated),
    )
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None
    assert context["timing_vs_acquisition"] == timing


def test_conflicting_undated_crossref_events_are_disputed() -> None:
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(_event("retraction", None), _event("reinstatement", None)),
    )
    assert signal["retraction_context"]["effective_status"] == "disputed"
    assert signal["finding"] == "unresolved"


def _undated_notice(kind: str, doi: str | None, record_id: int) -> dict:
    event = _event(kind, None)
    if doi is None:
        del event["DOI"]
    else:
        event["DOI"] = doi
    event["record-id"] = record_id
    return event


_PERMUTATIONS_3 = list(itertools.permutations(range(3)))
_PERMUTATION_3_IDS = ["".join(str(index) for index in order) for order in _PERMUTATIONS_3]


@pytest.mark.parametrize(
    ("winning_kind", "losing_kind", "verdict", "finding"),
    [
        ("retraction", "reinstatement", "retracted", "detected"),
        ("reinstatement", "retraction", "reinstated", "not_detected"),
    ],
    ids=["latest-retraction", "latest-reinstatement"],
)
@pytest.mark.parametrize("order", _PERMUTATIONS_3, ids=_PERMUTATION_3_IDS)
def test_undated_notice_with_settled_latest_kind_resolves_across_permutations(
    winning_kind: str,
    losing_kind: str,
    verdict: str,
    finding: str,
    order: tuple[int, int, int],
) -> None:
    notices = [
        _undated_notice(winning_kind, f"10.1234/{winning_kind}.undated", 42),
        _dated_notice(losing_kind, [2024, 2, 10], f"10.1234/{losing_kind}.feb", 43),
        _dated_notice(winning_kind, [2024, 3, 10], f"10.1234/{winning_kind}.mar", 44),
    ]
    ordered = [notices[index] for index in order]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*ordered))
    assert not carrier.validation_errors(signal)
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == verdict
    assert crossref["event_date"] is None
    assert context["effective_status"] == verdict
    assert context["retraction_event_date"] is None
    assert signal["finding"] == finding
    assert len(crossref["events"]) == 3


@pytest.mark.parametrize(
    ("winning_kind", "losing_kind", "verdict"),
    [
        ("retraction", "reinstatement", "retracted"),
        ("reinstatement", "retraction", "reinstated"),
    ],
    ids=["latest-retraction", "latest-reinstatement"],
)
@pytest.mark.parametrize(
    ("acquired", "timing"),
    [
        ("2024-03-09T00:00:00Z", "after_acquisition"),
        ("2024-03-10T00:00:00Z", "not_decidable"),
        ("2024-04-01T00:00:00Z", "not_decidable"),
    ],
    ids=["before-latest-dated", "same-day-as-latest-dated", "after-latest-dated"],
)
def test_undated_notice_with_settled_latest_kind_keeps_conservative_timing(
    winning_kind: str,
    losing_kind: str,
    verdict: str,
    acquired: str,
    timing: str,
) -> None:
    undated = _undated_notice(winning_kind, f"10.1234/{winning_kind}.undated", 42)
    earlier = _dated_notice(losing_kind, [2024, 2, 10], f"10.1234/{losing_kind}.feb", 43)
    later = _dated_notice(winning_kind, [2024, 3, 10], f"10.1234/{winning_kind}.mar", 44)
    signal = _resolve(
        entry=_entry(source_acquisition_date=acquired),
        openalex={"status": "degraded"},
        crossref=_cr(undated, earlier, later),
    )
    assert not carrier.validation_errors(signal)
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == verdict
    assert crossref["event_date"] is None
    assert context["effective_status"] == verdict
    assert context["retraction_event_date"] is None
    assert context["timing_vs_acquisition"] == timing


def test_undated_notice_with_separable_coarse_dates_resolves_conservatively() -> None:
    undated = _undated_notice("retraction", None, 42)
    february = _dated_notice("reinstatement", [2024, 2], "10.1234/reinstatement.feb", 43)
    march = _dated_notice("retraction", [2024, 3], "10.1234/retraction.mar", 44)
    signal = _resolve(
        entry=_entry(source_acquisition_date="2024-02-29T00:00:00Z"),
        openalex={"status": "degraded"},
        crossref=_cr(undated, february, march),
    )
    assert not carrier.validation_errors(signal)
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None
    assert context["timing_vs_acquisition"] == "after_acquisition"


@pytest.mark.parametrize(
    ("dated_later_kind", "opposing_kind"),
    [
        ("retraction", "reinstatement"),
        ("reinstatement", "retraction"),
    ],
    ids=[
        "undated-reinstatement-vs-later-retraction",
        "undated-retraction-vs-later-reinstatement",
    ],
)
@pytest.mark.parametrize("order", _PERMUTATIONS_3, ids=_PERMUTATION_3_IDS)
def test_undated_opposing_notice_remains_disputed_across_permutations(
    dated_later_kind: str,
    opposing_kind: str,
    order: tuple[int, int, int],
) -> None:
    notices = [
        _undated_notice(opposing_kind, f"10.1234/{opposing_kind}.undated", 42),
        _dated_notice(opposing_kind, [2024, 2, 10], f"10.1234/{opposing_kind}.feb", 43),
        _dated_notice(dated_later_kind, [2024, 3, 10], f"10.1234/{dated_later_kind}.mar", 44),
    ]
    ordered = [notices[index] for index in order]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*ordered))
    _assert_disputed_crossref(signal)


def test_undated_notices_of_both_kinds_remain_disputed_with_dated_notice() -> None:
    undated_retraction = _undated_notice("retraction", "10.1234/retraction.undated", 42)
    undated_reinstatement = _undated_notice("reinstatement", "10.1234/reinstatement.undated", 43)
    dated_retraction = _dated_notice("retraction", [2024, 3, 10], "10.1234/retraction.mar", 44)
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref=_cr(undated_retraction, undated_reinstatement, dated_retraction),
    )
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize("reverse_order", [False, True], ids=["input-order", "reversed"])
def test_undated_retraction_and_single_dated_reinstatement_remain_disputed(
    reverse_order: bool,
) -> None:
    undated_retraction = _undated_notice("retraction", "10.1234/retraction.undated", 42)
    dated_reinstatement = _dated_notice(
        "reinstatement", [2024, 2, 10], "10.1234/reinstatement.feb", 43
    )
    notices = (
        [dated_reinstatement, undated_retraction]
        if reverse_order
        else [undated_retraction, dated_reinstatement]
    )
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*notices))
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize(
    ("opposing_date", "same_kind_date"),
    [
        ([2024], [2024, 3, 10]),
        ([2024, 2, 10], [2024]),
        ([2024, 2, 10], "2024-02-10T15:00:00Z"),
        ("2024-02-10T15:00:00Z", "2024-02-10T15:00:00Z"),
    ],
    ids=[
        "coarse-opposing-overlaps-later-day",
        "day-opposing-overlaps-coarse-same-kind",
        "same-day-date-and-timestamp",
        "exact-tie-timestamp",
    ],
)
@pytest.mark.parametrize("order", _PERMUTATIONS_3, ids=_PERMUTATION_3_IDS)
def test_undated_notice_with_overlapping_dated_ranges_remains_disputed(
    opposing_date: list[int] | str,
    same_kind_date: list[int] | str,
    order: tuple[int, int, int],
) -> None:
    undated = _undated_notice("retraction", "10.1234/retraction.undated", 42)
    if isinstance(opposing_date, str):
        opposing = {
            **_event("reinstatement", opposing_date),
            "DOI": "10.1234/reinstatement.dated",
            "record-id": 43,
        }
    else:
        opposing = _dated_notice("reinstatement", opposing_date, "10.1234/reinstatement.dated", 43)
    if isinstance(same_kind_date, str):
        same_kind = {
            **_event("retraction", same_kind_date),
            "DOI": "10.1234/retraction.dated",
            "record-id": 44,
        }
    else:
        same_kind = _dated_notice("retraction", same_kind_date, "10.1234/retraction.dated", 44)
    notices = [undated, opposing, same_kind]
    ordered = [notices[index] for index in order]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*ordered))
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize(
    ("winning_kind", "losing_kind"),
    [
        ("retraction", "reinstatement"),
        ("reinstatement", "retraction"),
    ],
    ids=["shared-retraction-doi", "shared-reinstatement-doi"],
)
@pytest.mark.parametrize("order", _PERMUTATIONS_3, ids=_PERMUTATION_3_IDS)
def test_same_notice_group_with_undated_and_dated_reports_remains_disputed(
    winning_kind: str,
    losing_kind: str,
    order: tuple[int, int, int],
) -> None:
    shared_doi = f"10.1234/{winning_kind}.shared"
    notices = [
        _undated_notice(winning_kind, shared_doi, 42),
        _dated_notice(losing_kind, [2024, 2, 10], f"10.1234/{losing_kind}.feb", 43),
        _dated_notice(winning_kind, [2024, 3, 10], shared_doi, 44),
    ]
    ordered = [notices[index] for index in order]
    signal = _resolve(openalex={"status": "degraded"}, crossref=_cr(*ordered))
    _assert_disputed_crossref(signal)


@pytest.mark.parametrize(
    "same_notice_doi", [False, True], ids=["distinct-notice-doi", "same-notice-doi"]
)
def test_undated_update_to_respects_same_notice_grouping_with_updated_by(
    same_notice_doi: bool,
) -> None:
    dated_retraction_doi = "10.1234/retraction.mar"
    undated_notice_doi = (
        dated_retraction_doi if same_notice_doi else "10.1234/retraction.undated"
    )
    cited = {
        "DOI": DOI,
        "updated-by": [
            _dated_notice("reinstatement", [2024, 2, 10], "10.1234/reinstatement.feb", 43),
            _dated_notice("retraction", [2024, 3, 10], dated_retraction_doi, 44),
        ],
    }
    undated_notice = {
        "DOI": undated_notice_doi,
        "update-to": [{
            "DOI": DOI,
            "type": "retraction",
            "source": "crossref",
            "record-id": 42,
        }],
    }
    signal = _resolve(
        openalex={"status": "degraded"},
        crossref={"status": "checked", "records": [cited, undated_notice]},
    )
    if same_notice_doi:
        _assert_disputed_crossref(signal)
        return
    assert not carrier.validation_errors(signal)
    context = signal["retraction_context"]
    crossref = context["resolver_observations"][1]
    assert crossref["verdict"] == "retracted"
    assert crossref["event_date"] is None
    assert context["effective_status"] == "retracted"
    assert context["retraction_event_date"] is None


def test_resolver_disagreement_is_visible_and_never_terminal() -> None:
    signal = _resolve(openalex=_oa(False))
    assert signal["retraction_context"]["resolver_agreement"] == "disagree"
    assert signal["retraction_context"]["effective_status"] == "disputed"
    assert signal["terminal_policy"]["eligible"] is False


def test_missing_acquisition_date_is_not_decidable() -> None:
    signal = _resolve(entry=_entry(source_acquisition_date=None))
    assert signal["retraction_context"]["timing_vs_acquisition"] == "not_decidable"


def test_retraction_after_acquisition_is_refresh_context() -> None:
    signal = _resolve()
    assert signal["retraction_context"]["timing_vs_acquisition"] == "after_acquisition"


@pytest.mark.parametrize(
    ("parts", "acquired", "timing"),
    [
        ([2024, 2], "2024-02-01T00:00:00Z", "not_decidable"),
        ([2024, 2], "2024-02-10T12:00:00Z", "not_decidable"),
        ([2024, 2], "2024-02-29T23:00:00Z", "not_decidable"),
        ([2024, 2], "2024-01-31T00:00:00Z", "after_acquisition"),
        ([2024, 2], "2024-03-01T00:00:00Z", "before_acquisition"),
        ([2024], "2023-12-31T00:00:00Z", "after_acquisition"),
        ([2024], "2024-01-01T00:00:00Z", "not_decidable"),
        ([2024], "2024-06-15T00:00:00Z", "not_decidable"),
        ([2024], "2024-12-31T23:00:00Z", "not_decidable"),
        ([2024], "2025-01-01T00:00:00Z", "before_acquisition"),
        ([2024, 2, 10], "2024-02-10T15:00:00Z", "same_day"),
        ([2024, 2, 10], "2024-02-09T00:00:00Z", "after_acquisition"),
        ([2024, 2, 10], "2024-02-11T00:00:00Z", "before_acquisition"),
    ],
)
def test_acquisition_timing_uses_the_crossref_date_range(
    parts: list[int],
    acquired: str,
    timing: str,
) -> None:
    signal = _resolve(
        entry=_entry(source_acquisition_date=acquired),
        openalex={"status": "degraded"},
        crossref=_cr(_date_parts_event("retraction", parts)),
    )
    context = signal["retraction_context"]
    assert context["timing_vs_acquisition"] == timing
    if len(parts) < 3:
        assert context["resolver_observations"][1]["event_date"] is None
        assert context["retraction_event_date"] is None


def test_obtained_at_is_never_substituted_for_acquisition_date() -> None:
    entry = _entry(source_acquisition_date=None, obtained_at="2026-01-15T00:00:00Z")
    signal = _resolve(entry=entry)
    assert signal["retraction_context"]["source_acquisition_date"] is None
    assert signal["retraction_context"]["timing_vs_acquisition"] == "not_decidable"


def test_worst_tier_wins_for_multi_claim_citation() -> None:
    signal = _resolve(
        affected_claims=["claim:minor", "claim:main"],
        claim_impacts={"claim:minor": "OTHER", "claim:main": "HIGH-IMPACT"},
    )
    assert signal["retraction_context"]["load_bearing"] == "high_impact"
    assert signal["retraction_context"]["claim_join_rule"] == "worst_tier_wins"


def test_manual_entry_with_doi_is_attemptable() -> None:
    signal = _resolve(entry=_entry(obtained_via="manual"))
    assert signal["check_status"] == "checked"
    assert signal["finding"] == "detected"


def test_manual_entry_without_doi_is_unresolved_not_clean() -> None:
    entry = _entry(obtained_via="manual")
    del entry["doi"]
    signal = _resolve(entry=entry)
    assert signal["check_status"] == "not_checked"
    assert signal["finding"] == "unresolved"
    assert signal["retraction_context"]["doi"] is None


def test_doi_less_entry_ignores_supplied_title_match_metadata() -> None:
    entry = _entry()
    del entry["doi"]
    signal = _resolve(entry=entry, openalex=_oa(True), crossref=_cr(_event("retraction")))
    assert signal["retraction_context"]["effective_status"] == "unknown"


def test_declaration_without_notice_does_not_waive_strict() -> None:
    signal = _resolve(declaration={"declared": True, "declaration_id": "decl-1"})
    assert signal["terminal_policy"]["eligible"] is True
    assert signal["retraction_context"]["declared_legitimate_citation"]["deterministic_exception"] is False


def test_boolean_declaration_without_auditable_ids_does_not_waive_strict() -> None:
    signal = _resolve(declaration={
        "declared": True,
        "retraction_notice_cited": True,
    })
    assert signal["retraction_context"]["declared_legitimate_citation"]["deterministic_exception"] is False
    assert signal["terminal_policy"]["eligible"] is True


def test_declaration_plus_notice_disables_strict_without_context_judgment() -> None:
    signal = _resolve(declaration={
        "declared": True,
        "declaration_id": "decl-1",
        "retraction_notice_cited": True,
        "notice_citation_key": "notice2026",
    })
    context = signal["retraction_context"]["declared_legitimate_citation"]
    assert context["deterministic_exception"] is True
    assert context["contextual_judgment"] == "not_performed"
    assert signal["terminal_policy"]["eligible"] is False
    assert status.evaluate_retraction_policy(signal, "strict") is None


def test_advisory_default_never_emits_terminal_token() -> None:
    assert status.evaluate_retraction_policy(_resolve(), None) is None
    assert status.evaluate_retraction_policy(_resolve(), "advisory") is None


def test_strict_emits_generic_terminal_token() -> None:
    token = status.evaluate_retraction_policy(_resolve(), "strict")
    assert token == "TERMINAL-BLOCK severity=HIGH-BLOCK policy=retraction reason=retracted_reference mode=strict"
    assert "CONTAMINATED-" not in token


def test_stale_signal_is_visible_but_not_strict_eligible() -> None:
    signal = status.resolve_retraction_signal(
        _entry(),
        openalex=_oa(True),
        crossref=_cr(_event("retraction")),
        checked_at="2026-06-01T00:00:00Z",
        recorded_at=NOW,
        stale_after="2026-08-01T00:00:00Z",
    )
    assert signal["provenance"]["freshness"] == "stale"
    assert signal["terminal_policy"]["eligible"] is False


def test_reason_codes_are_only_carried_when_served() -> None:
    plain = _resolve()
    enriched = _resolve(crossref={
        **_cr(_event("retraction")),
        "retraction_reasons": ["Data falsification", "Data falsification", "Error"],
    })
    assert plain["retraction_context"]["reason_availability"] == "not_served"
    assert plain["retraction_context"]["retraction_reasons"] == []
    assert enriched["retraction_context"]["reason_availability"] == "served"
    assert enriched["retraction_context"]["retraction_reasons"] == ["Data falsification", "Error"]


def test_policy_slug_composes_in_sorted_existing_grammar() -> None:
    slug = status.citation_policy_slug({
        "retraction": "strict",
        "citation_existence": "strict",
        "submission_package": "strict",
    })
    assert slug == "citation_existence.strict+retraction.strict"


def test_retraction_cache_current_round_trip(tmp_path: Path) -> None:
    cache = status.RetractionStatusCache(tmp_path / "cache.sqlite")
    cache.put(DOI.upper(), "openalex", {"status": "checked", "verdict": "not_retracted"}, checked_at=NOW)
    found = cache.lookup(DOI, "openalex", now="2026-08-20T00:00:00Z")
    assert found == {
        "cache_state": "current",
        "checked_at": NOW,
        "observation": {"status": "checked", "verdict": "not_retracted"},
    }


def test_retraction_cache_marks_non_retracted_row_stale_for_revalidation(tmp_path: Path) -> None:
    cache = status.RetractionStatusCache(tmp_path / "cache.sqlite")
    cache.put(DOI, "crossref", {"status": "checked", "verdict": "not_retracted"}, checked_at=NOW)
    found = cache.lookup(DOI, "crossref", now="2026-09-20T00:00:00Z")
    assert found is not None
    assert found["cache_state"] == "stale"
    assert found["observation"]["verdict"] == "not_retracted"


def test_cache_preserves_degraded_instead_of_coercing_clean(tmp_path: Path) -> None:
    cache = status.RetractionStatusCache(tmp_path / "cache.sqlite")
    cache.put(DOI, "openalex", {"status": "degraded", "verdict": "unknown"}, checked_at=NOW)
    found = cache.lookup(DOI, "openalex", now=NOW)
    assert found is not None
    assert found["observation"] == {"status": "degraded", "verdict": "unknown"}


def test_cache_rejects_untyped_status(tmp_path: Path) -> None:
    cache = status.RetractionStatusCache(tmp_path / "cache.sqlite")
    with pytest.raises(ValueError, match="typed status"):
        cache.put(DOI, "openalex", {"status": "clean"}, checked_at=NOW)


def test_v1_carrier_remains_backward_compatible() -> None:
    fixture = json.loads(
        (SCRIPTS / "fixtures/bibliographic_integrity_signals/retraction.json").read_text(encoding="utf-8")
    )
    assert not carrier.validation_errors(fixture)


def test_v11_schema_requires_retraction_context() -> None:
    fixture = json.loads(
        (SCRIPTS / "fixtures/bibliographic_integrity_signals/retraction.json").read_text(encoding="utf-8")
    )
    fixture["schema_version"] = status.SCHEMA_VERSION
    validator = Draft202012Validator(
        carrier.load_schema(), format_checker=Draft202012Validator.FORMAT_CHECKER
    )
    assert any("retraction_context" in error.message for error in validator.iter_errors(fixture))


def test_v1_schema_rejects_v11_context() -> None:
    signal = _resolve()
    signal["schema_version"] = "bibliographic-integrity-signal/1.0"
    assert carrier.validation_errors(signal)


def test_cli_emits_valid_signal(tmp_path: Path) -> None:
    payload = {
        "entry": _entry(),
        "openalex": _oa(True),
        "crossref": _cr(_event("retraction")),
        "checked_at": NOW,
        "recorded_at": NOW,
        "stale_after": STALE_AFTER,
    }
    path = tmp_path / "input.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "retraction_status.py"), str(path)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["finding"] == "detected"


def test_signal_is_json_round_trip_stable() -> None:
    signal = _resolve()
    assert json.loads(json.dumps(copy.deepcopy(signal), sort_keys=True)) == signal


def test_retraction_context_survives_advisory_projection() -> None:
    rendered = carrier.render_advisory_section([_resolve()])
    assert rendered.count("## Bibliographic Integrity Advisories") == 1
    assert "effective=retracted" in rendered
    assert "agreement=agree" in rendered
    assert "legitimate_exception=false" in rendered
    assert "<!--ref:" not in rendered


def test_terminal_policy_schema_accepts_retraction_without_default() -> None:
    schema = json.loads(
        (REPO_ROOT / "shared/contracts/passport/terminal_policies.schema.json").read_text(encoding="utf-8")
    )
    retraction = schema["properties"]["retraction"]
    assert set(retraction["enum"]) == {"advisory", "strict"}
    assert "default" not in retraction
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors({"retraction": "strict"})) == []


def test_authority_and_policy_surfaces_are_wired() -> None:
    required = {
        "academic-pipeline/agents/pipeline_orchestrator_agent.md": (
            "policy=retraction",
            "reason=retracted_reference",
            "Ignore legacy",
            "`retraction_check` for both status and policy",
        ),
        "academic-paper/agents/formatter_agent.md": (
            "`contamination_triangulation`, `citation_existence`, `retraction`, `temporal_integrity`",
            "formatter never evaluates it",
        ),
        "deep-research/agents/bibliography_agent.md": (
            "Retraction Status Production (#651)",
            "Do not write or update legacy",
        ),
        "deep-research/agents/ethics_review_agent.md": (
            "Retraction-status authority",
            "does not independently label retraction CRITICAL or block delivery",
        ),
        "shared/references/firm_rules.md": (
            "R-L3-2-F",
            "No retraction advisory marker token is minted",
        ),
    }
    for relative, needles in required.items():
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        for needle in needles:
            assert needle in text, f"{relative} missing {needle!r}"


def test_schema_rejects_stale_strict_eligible_row() -> None:
    signal = _resolve()
    signal["provenance"]["freshness"] = "stale"
    assert carrier.validation_errors(signal)


def test_schema_rejects_fabricated_legitimate_exception() -> None:
    signal = _resolve(declaration={
        "declared": True,
        "declaration_id": "decl-1",
        "retraction_notice_cited": True,
        "notice_citation_key": "notice2026",
    })
    signal["retraction_context"]["declared_legitimate_citation"]["declared"] = False
    assert carrier.validation_errors(signal)


def test_schema_binds_reason_availability_to_nonempty_reasons() -> None:
    signal = _resolve(crossref={
        **_cr(_event("retraction")),
        "retraction_reasons": ["Error"],
    })
    signal["retraction_context"]["retraction_reasons"] = []
    assert carrier.validation_errors(signal)
