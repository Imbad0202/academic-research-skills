#!/usr/bin/env python3
"""Tests for scripts/check_manuscript_retractions.py (#1108).

Every fixture is synthetic and hermetic: the clients are fakes, so no test
reaches the network.
"""
from __future__ import annotations

import urllib.parse
from pathlib import Path

import pytest

from scripts import check_manuscript_retractions as cmr

SCRIPT = Path(cmr.__file__)

RETRACTED = "10.1000/retracted"
CLEAN = "10.1000/clean"
DATACITE = "10.5281/zenodo.1"
NOFLAG = "10.1000/noflag"
DOWN = "10.1000/down"
DISPUTED = "10.1000/disputed"
CRDOWN = "10.1000/crdown"
OADOWN = "10.1000/oadown"
SPLIT = "10.1000/split"
UNDERSCORE = "10.1007/978-3-030-58529-7_15"


def _notice(kind: str = "retraction") -> dict:
    return {"DOI": "10.1000/notice", "type": kind, "updated": {"date-time": "2026-03-01T00:00:00Z"}}


class FakeOpenAlex:
    def __init__(self, table: dict):
        self.table, self.calls, self.requests = table, [], []

    def _get(self, path, query):
        self.requests.append((path, dict(query)))  # the exact path and query that would be sent
        doi = urllib.parse.unquote(path.removeprefix("/works/doi:"))
        self.calls.append(doi)
        value = self.table.get(doi, {})
        if isinstance(value, Exception):
            raise value
        return value


class FakeCrossref:
    def __init__(self, table: dict):
        self.table, self.calls, self.requests = table, [], []

    def _get(self, path, query):
        self.requests.append((path, dict(query)))
        doi = urllib.parse.unquote(path.removeprefix("/works/"))
        self.calls.append(doi)
        value = self.table.get(doi)
        if isinstance(value, Exception):
            raise value
        return {"message": value} if value else {}


def make_clients(oa: dict, cr: dict):
    pair = (FakeOpenAlex(oa), FakeCrossref(cr))
    return pair, lambda: pair


OA = {
    RETRACTED: {"id": "W1", "doi": RETRACTED, "is_retracted": True},
    CLEAN: {"id": "W2", "doi": CLEAN, "is_retracted": False},
    DATACITE: {"id": "W3", "doi": DATACITE, "is_retracted": False},
    NOFLAG: {"id": "W4", "doi": NOFLAG, "title": "No flag here"},
    DOWN: cmr.OpenAlexUnavailable("down"),
    DISPUTED: {"id": "W6", "doi": DISPUTED, "is_retracted": False},
    CRDOWN: {"id": "W7", "doi": CRDOWN, "is_retracted": False},
    OADOWN: cmr.OpenAlexUnavailable("down"),
    SPLIT: {"id": "W8", "doi": SPLIT, "is_retracted": False},
    UNDERSCORE: {"id": "W9", "doi": UNDERSCORE, "is_retracted": False},
}
CR = {
    RETRACTED: {"DOI": RETRACTED, "updated-by": [_notice()]},
    CLEAN: {"DOI": CLEAN},
    DOWN: cmr.CrossrefUnavailable("down"),
    DISPUTED: {"DOI": DISPUTED, "updated-by": [_notice()]},
    CRDOWN: cmr.CrossrefUnavailable("down"),
    OADOWN: {"DOI": OADOWN},
    SPLIT: {"DOI": SPLIT, "updated-by": [{"DOI": "10.1000/n1", "type": "retraction"}, {"DOI": "10.1000/n2", "type": "reinstatement"}]},
    UNDERSCORE: {"DOI": UNDERSCORE},
}


def write_list(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "dois.txt"
    path.write_text(body, encoding="utf-8")
    return path


def report_for(tmp_path: Path, body: str, oa=OA, cr=CR):
    pair, factory = make_clients(oa, cr)
    return cmr.build_report(write_list(tmp_path, body), factory), pair


# --- check: parsing --------------------------------------------------------


def test_parse_list_ignores_comments_and_blanks_and_counts_other_lines():
    entries, invalid = cmr.parse_list(
        "# comment\n\n   \n10.1000/a\tlines 3\n10.1000/a  Section 2\nnot a doi\n  # indented comment\n"
        "https://doi.org/10.1000/B\n"
    )
    assert [(e["doi"], e["locations"]) for e in entries] == [
        ("10.1000/a", ["lines 3", "Section 2"]),
        ("10.1000/b", []),
    ]
    assert invalid == [6]


# --- check: lookups and verdicts ------------------------------------------


def test_only_dois_left_in_the_edited_list_are_looked_up(tmp_path):
    report, (oa, cr) = report_for(tmp_path, f"{CLEAN}\tlines 2\n# {RETRACTED}\n")
    assert oa.calls == [CLEAN] and cr.calls == [CLEAN]
    assert [i["doi"] for i in report["items"]] == [CLEAN]


def test_retracted_hit_names_the_manuscript_location(tmp_path):
    report, _ = report_for(tmp_path, f"{RETRACTED}\tlines 12, 45\n")
    text = cmr.render(report)
    assert report["items"][0]["status"] == "retracted"
    assert f"`{RETRACTED}` (lines 12, 45)" in text and "2026-03-01" in text
    assert "does not decide the effect" in text


def test_openalex_only_dois_are_listed_with_locations_and_not_hidden_as_clean(tmp_path):
    report, _ = report_for(tmp_path, f"{DATACITE}\tlines 7\n{CLEAN}\tlines 8\n")
    items = {i["doi"]: i for i in report["items"]}
    assert items[DATACITE]["openalex_only"] and items[DATACITE]["status"] == "not_retracted"
    assert not items[CLEAN]["openalex_only"]
    text = cmr.render(report)
    heading = [ln for ln in text.splitlines() if ln.startswith("OpenAlex-only verdicts")]
    assert heading and "1 DOI(s)" in heading[0]
    assert f"- `{DATACITE}` (lines 7): OpenAlex not retracted; Crossref unknown (no record)." in text
    assert CLEAN not in text.split("OpenAlex-only verdicts")[1]


def test_unknown_stays_unknown_and_makes_coverage_partial(tmp_path):
    report, _ = report_for(tmp_path, f"{NOFLAG}\tlines 3\n{DOWN}\tlines 4\n{CLEAN}\n")
    items = {i["doi"]: i for i in report["items"]}
    assert items[NOFLAG]["status"] == "unknown" and items[DOWN]["status"] == "unknown"
    assert items[CLEAN]["status"] == "not_retracted"
    assert report["state"] == "partial"
    text = cmr.render(report)
    assert "(partial)" in text and "unknown: 2" in text
    assert "flag missing" in text and "unavailable" in text
    assert "not \"not retracted\"" in text


def test_a_doi_neither_index_knows_is_unknown_not_clean(tmp_path):
    report, _ = report_for(tmp_path, "10.9999/nowhere\tlines 1\n")
    assert report["items"][0]["status"] == "unknown"
    assert report["items"][0]["openalex"]["detail"] == "no_record"
    assert report["items"][0]["openalex_only"] is False


def test_disagreeing_indexes_are_reported_as_disputed(tmp_path):
    report, _ = report_for(tmp_path, f"{DISPUTED}\tlines 9\n")
    assert report["items"][0]["status"] == "disputed"
    assert "Disputed" in cmr.render(report)


def test_invalid_list_lines_are_listed_and_make_coverage_partial(tmp_path):
    report, _ = report_for(tmp_path, f"{CLEAN}\nbroken line\n")
    assert report["state"] == "partial" and report["invalid"] == [2]
    text = cmr.render(report)
    assert "list line 2" in text and "broken line" not in text


def test_empty_list_reports_nothing_checked_and_calls_no_client(tmp_path):
    def forbidden():
        raise AssertionError("no client should be built for an empty list")

    report = cmr.build_report(write_list(tmp_path, "# nothing left\n"), forbidden)
    text = cmr.render(report)
    assert report["items"] == [] and "No DOIs were listed to check." in text
    assert cmr._TEXT["en"]["scope"] in text


def test_untrusted_location_text_is_escaped(tmp_path):
    report, _ = report_for(tmp_path, f"{RETRACTED}\t**bold** <b>x</b> [l](u) | `c`\n")
    text = cmr.render(report)
    assert "<b>" not in text and "\\*\\*bold\\*\\*" in text and "\\[l\\]" in text and "\\|" in text


def test_zh_tw_report_renders_the_same_sections(tmp_path):
    report, _ = report_for(tmp_path, f"{RETRACTED}\tlines 1\n{DATACITE}\tlines 2\n{NOFLAG}\n")
    text = cmr.render(report, "zh-TW")
    assert "已撤稿" in text and "僅依 OpenAlex 判定" in text and "狀態不明" in text
    assert "本查核只涵蓋清單檔中的 DOI" in text


# --- check: CLI ------------------------------------------------------------


def test_unreadable_list_stops_with_exit_2(tmp_path, capsys):
    assert cmr.main(["check", "--list", str(tmp_path / "gone.txt")]) == 2
    assert capsys.readouterr().err.startswith("STOP: cannot read list file")


def test_non_utf8_list_stops_with_exit_2(tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe\x00")
    assert cmr.main(["check", "--list", str(bad)]) == 2
    assert "STOP:" in capsys.readouterr().err


def test_check_prints_the_report_and_exits_zero(tmp_path, capsys):
    _, factory = make_clients(OA, CR)
    path = write_list(tmp_path, f"{RETRACTED}\tlines 4\n")
    assert cmr.main(["check", "--list", str(path), "--lang", "en"], clients=factory) == 0
    out = capsys.readouterr().out
    assert out.startswith(cmr._TEXT["en"]["title"]) and RETRACTED in out


def test_coverage_is_complete_only_when_every_doi_is_settled_and_every_line_read(tmp_path):
    settled, _ = report_for(tmp_path, f"{CLEAN}\tlines 1\n{RETRACTED}\tlines 2\n")
    assert settled["state"] == "checked"
    assert "(complete)" in cmr.render(settled)
    only_unknown, _ = report_for(tmp_path, f"{NOFLAG}\tlines 3\n")
    assert only_unknown["state"] == "partial"
    # Every DOI settled, but one list line could not be read: still partial.
    with_invalid, _ = report_for(tmp_path, f"{CLEAN}\tlines 1\nnot a doi\n{RETRACTED}\tlines 2\n")
    assert [i["status"] for i in with_invalid["items"]] == ["not_retracted", "retracted"]
    assert with_invalid["invalid"] == [2] and with_invalid["state"] == "partial"
    assert "(partial)" in cmr.render(with_invalid)


# --- check: record shape and stale date -----------------------------------


@pytest.mark.parametrize("message", [{}, "junk", ["x"], None])
def test_an_unreadable_crossref_message_is_degraded_not_no_record(message):
    class Client:
        def _get(self, path, query):
            return {"message": message}

    envelope, detail = cmr._crossref(Client(), "10.1000/x")
    assert detail == "degraded" and envelope == {"status": "degraded"}


@pytest.mark.parametrize("body", [["x"], "junk", 7])
def test_a_non_object_body_is_degraded_for_both_indexes(body):
    class Client:
        def _get(self, path, query):
            return body

    assert cmr._crossref(Client(), "10.1000/x")[1] == "degraded"
    assert cmr._openalex(Client(), "10.1000/x")[1] == "degraded"


def test_an_empty_body_from_a_404_is_still_no_record():
    class Client:
        def _get(self, path, query):
            return {}

    assert cmr._crossref(Client(), "10.1000/x") == ({"status": "checked", "records": []}, "no_record")
    assert cmr._openalex(Client(), "10.1000/x") == ({"status": "checked", "record": {}}, "no_record")


def test_stale_after_is_the_revalidation_window_after_the_check_time(tmp_path, monkeypatch):
    seen = {}
    real = cmr.resolve_retraction_signal

    def spy(entry, **kwargs):
        seen.update(checked_at=kwargs["checked_at"], stale_after=kwargs["stale_after"])
        return real(entry, **kwargs)

    monkeypatch.setattr(cmr, "resolve_retraction_signal", spy)
    _, factory = make_clients(OA, CR)
    now = cmr.datetime(2026, 1, 1, tzinfo=cmr.timezone.utc)
    cmr.build_report(write_list(tmp_path, f"{CLEAN}\n"), factory, now=now)
    expected = now + cmr.timedelta(days=cmr.CACHE_REVALIDATE_DAYS)
    assert seen["checked_at"] == "2026-01-01T00:00:00Z"
    assert seen["stale_after"] == expected.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert seen["stale_after"] > seen["checked_at"]


# --- maintainer review of 5f436a78 (items 1-12) ---------------------------


def test_only_the_doi_field_is_sent_never_the_note(tmp_path):
    body = f"{CLEAN} Section 2\tp. 4\n{DATACITE}\tSection 3 10.9999/other\n"
    report, (oa, cr) = report_for(tmp_path, body)
    select = {"select": cmr._OA_FIELDS}
    assert oa.requests == [("/works/doi:10.1000%2Fclean", select), ("/works/doi:10.5281%2Fzenodo.1", select)]
    assert cr.requests == [("/works/10.1000%2Fclean", {}), ("/works/10.5281%2Fzenodo.1", {})]
    assert [i["locations"] for i in report["items"]] == [["Section 2\tp. 4"], ["Section 3 10.9999/other"]]


def test_parse_list_splits_on_the_first_whitespace_run_and_checks_the_whole_doi_field():
    entries, invalid = cmr.parse_list("10.1000/a Section 2\tp. 4\n10.1000/b\t\t note\n10.1000/c<x note\n")
    assert [(e["doi"], e["locations"]) for e in entries] == [
        ("10.1000/a", ["Section 2\tp. 4"]),
        ("10.1000/b", ["note"]),
    ]
    assert invalid == [3]


def test_a_list_saved_with_a_byte_order_mark_is_read_from_its_first_line():
    assert cmr.parse_list("\ufeff# comment\n10.1000/a\n") == ([{"doi": "10.1000/a", "locations": []}], [])
    assert cmr.parse_list("\ufeff10.1000/a\tlines 1\n")[0] == [{"doi": "10.1000/a", "locations": ["lines 1"]}]


def test_a_bom_list_file_is_checked_from_the_first_line(tmp_path):
    path = tmp_path / "bom.txt"
    path.write_bytes("\ufeff10.1000/clean\n".encode("utf-8"))
    _, factory = make_clients(OA, CR)
    report = cmr.build_report(path, factory)
    assert [i["doi"] for i in report["items"]] == [CLEAN] and report["invalid"] == []


def test_a_failed_source_makes_the_run_partial_and_the_row_names_it(tmp_path):
    report, _ = report_for(tmp_path, f"{CRDOWN}\tlines 5\n{OADOWN}\tlines 6\n{CLEAN}\n")
    items = {i["doi"]: i for i in report["items"]}
    assert items[CRDOWN]["status"] == "not_retracted" and items[OADOWN]["status"] == "not_retracted"
    assert report["state"] == "partial"
    text = cmr.render(report)
    assert "(partial)" in text and "One index gave no verdict" in text and "2 DOI(s)" in text
    assert f"`{CRDOWN}` (lines 5): OpenAlex not retracted; Crossref unknown (unavailable or unreadable)." in text
    assert f"`{OADOWN}` (lines 6): OpenAlex unknown (unavailable or unreadable); Crossref not retracted." in text
    assert f"`{CLEAN}`" not in text


def test_a_retracted_doi_with_a_failed_source_stays_retracted_and_partial(tmp_path):
    oa = {**OA, RETRACTED: {"id": "W1", "doi": RETRACTED, "is_retracted": True}}
    cr = {**CR, RETRACTED: cmr.CrossrefUnavailable("down")}
    report, _ = report_for(tmp_path, f"{RETRACTED}\tlines 1\n", oa=oa, cr=cr)
    assert report["items"][0]["status"] == "retracted" and report["state"] == "partial"
    assert "Crossref unknown (unavailable or unreadable)" in cmr.render(report)


def test_doi_text_in_a_code_span_has_no_backslash_escapes(tmp_path):
    cr = {k: v for k, v in CR.items() if k != UNDERSCORE}  # OpenAlex-only, so the row is listed
    report, _ = report_for(tmp_path, f"{UNDERSCORE}\tlines 2\n{RETRACTED}\tlines 3\n", cr=cr)
    text = cmr.render(report)
    assert report["items"][0]["openalex_only"]
    assert f"`{UNDERSCORE}`" in text and "\\_" not in text


def test_code_span_fence_is_longer_than_any_backtick_run_in_the_value():
    assert cmr._code("10.1000/a") == "`10.1000/a`"
    assert cmr._code("a`b") == "``a`b``"
    assert cmr._code("a``b`") == "``` a``b` ```"
    assert cmr._code("`x") == "`` `x ``"


def test_invalid_lines_are_reported_by_number_only(tmp_path):
    note = "Reviewer 2 is my former supervisor, see the private email thread"
    report, _ = report_for(tmp_path, f"{CLEAN}\n{note}\n``` injected\n")
    text = cmr.render(report)
    assert report["invalid"] == [2, 3]
    assert "- list line 2 (does not start with a valid DOI)" in text
    assert "- list line 3 (does not start with a valid DOI)" in text
    assert "（開頭不是有效的 DOI）" in cmr.render(report, "zh-TW")
    assert "supervisor" not in text and "injected" not in text


def test_decode_errors_give_the_position_and_never_the_bytes(tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"10.1000/a secretword " + bytes([0xFF, 0xFE]))
    assert cmr.main(["check", "--list", str(bad)]) == 2
    err = capsys.readouterr().err
    assert "not valid UTF-8 (error at byte 21)" in err and "secretword" not in err and "0xff" not in err.lower()


def test_disputed_covers_a_conflict_inside_one_index(tmp_path):
    report, _ = report_for(tmp_path, f"{SPLIT}\tlines 4\n")
    item = report["items"][0]
    assert item["status"] == "disputed" and item["openalex"]["verdict"] == "not_retracted"
    text = cmr.render(report)
    assert "or one index reports conflicting retraction events" in text
    assert "單一索引內的撤稿事件互相矛盾" in cmr.render(report, "zh-TW")


# --- maintainer review of d5c666df (items 1-10) ----------------------------


def test_resolver_url_in_list_strips_query_and_fragment_while_keeping_bare_hash(tmp_path):
    bare_hash = "10.1000/g#keep"
    oa_table = {**OA, bare_hash: {"id": "W10", "doi": bare_hash, "is_retracted": False}}
    cr_table = {**CR, bare_hash: {"DOI": bare_hash}}
    body = (
        "https://doi.org/10.1000/clean?access_token=private123#frag\tlines 2\n"
        "http://dx.doi.org/10.1000/clean?session=secret456\tlines 5\n"
        f"{bare_hash}\tlines 8\n"
    )
    report, (oa, cr) = report_for(tmp_path, body, oa=oa_table, cr=cr_table)
    select = {"select": cmr._OA_FIELDS}
    assert oa.requests == [
        ("/works/doi:10.1000%2Fclean", select),
        ("/works/doi:10.1000%2Fg%23keep", select),
    ]
    assert cr.requests == [
        ("/works/10.1000%2Fclean", {}),
        ("/works/10.1000%2Fg%23keep", {}),
    ]
    rendered = cmr.render(report)
    for secret in ("private123", "secret456", "access_token", "session", "#frag"):
        assert secret not in repr(oa.requests) and secret not in repr(cr.requests) and secret not in rendered
    assert [(i["doi"], i["locations"]) for i in report["items"]] == [
        (CLEAN, ["lines 2", "lines 5"]),
        (bare_hash, ["lines 8"]),
    ]


def test_percent_encoded_resolver_url_is_decoded_once_in_the_list(tmp_path):
    paren_doi = "10.1000/a(b)"
    oa_table = {paren_doi: {"id": "W11", "doi": paren_doi, "is_retracted": False}}
    cr_table = {paren_doi: {"DOI": paren_doi}}
    select = {"select": cmr._OA_FIELDS}
    body = "https://doi.org/10.1000/a%28b%29\tlines 1\nhttps://doi.org/10.1000/a%28b%29?utm=1\tlines 2\n"
    (oa, cr), factory = make_clients(oa_table, cr_table)
    report = cmr.build_report(write_list(tmp_path, body), factory)
    assert report["state"] == "checked" and [i["doi"] for i in report["items"]] == [paren_doi]
    assert report["items"][0]["locations"] == ["lines 1", "lines 2"]
    assert oa.requests == [("/works/doi:10.1000%2Fa%28b%29", select)]
    assert cr.requests == [("/works/10.1000%2Fa%28b%29", {})]


def test_a_listed_cjk_doi_is_kept():
    entries, invalid = cmr.parse_list("10.1000/a\u7814\u7a76\tlines 1\nhttps://doi.org/10.1000/c\u7814\u7a76#sec\n")
    assert invalid == []
    assert [e["doi"] for e in entries] == ["10.1000/a\u7814\u7a76", "10.1000/c\u7814\u7a76"]


def test_empty_doi_suffix_is_rejected_in_parse_list():
    assert cmr.parse_list("https://doi.org/10.1000/#abstract\n10.1000/\n") == ([], [1, 2])
    entries, invalid = cmr.parse_list("http://dx.doi.org/10.1000/?q=1\nhttps://doi.org/10.1000/valid#sec\n")
    assert invalid == [1] and [e["doi"] for e in entries] == ["10.1000/valid"]


@pytest.mark.parametrize("message", [{"unexpected": True}, {"DOI": "10.9999/other"}])
def test_nonempty_crossref_message_without_matching_doi_is_degraded_and_partial(tmp_path, message):
    class BadCrossref:
        def _get(self, path, query):
            return {"message": message}

    assert cmr._crossref(BadCrossref(), CLEAN) == ({"status": "degraded"}, "degraded")
    pair = (FakeOpenAlex(OA), BadCrossref())
    report = cmr.build_report(write_list(tmp_path, f"{CLEAN}\tlines 3\n"), lambda: pair)
    text = cmr.render(report)
    assert report["state"] == "partial"
    assert "(partial)" in text and "(complete)" not in text
    assert "One index gave no verdict (not retracted in the other index; 1 DOI(s)):" in text
    assert f"`{CLEAN}` (lines 3): OpenAlex not retracted; Crossref unknown (unavailable or unreadable)." in text


def test_list_with_only_invalid_lines_reports_zero_checked_partial_not_empty(tmp_path):
    report, _ = report_for(tmp_path, "broken line\nanother bad line\n")
    assert report["state"] == "partial" and report["items"] == [] and report["invalid"] == [1, 2]
    en = cmr.render(report, "en")
    zh = cmr.render(report, "zh-TW")
    assert "DOIs checked: 0 (partial)." in en and "No DOIs were listed to check." not in en
    assert "- list line 1 (does not start with a valid DOI)" in en
    assert "已查 DOI：0 筆（部分）。" in zh and "清單中沒有待查的 DOI。" not in zh
    assert "- 清單第 1 行（開頭不是有效的 DOI）" in zh


def test_degraded_reinstated_and_retracted_rows_appear_once_and_count_matches(tmp_path):
    reinstated_oadown = "10.1000/reinstated-oadown"
    retracted_crdown = "10.1000/retracted-crdown"
    oa_table = {
        **OA,
        reinstated_oadown: cmr.OpenAlexUnavailable("down"),
        retracted_crdown: {"id": "W12", "doi": retracted_crdown, "is_retracted": True},
    }
    cr_table = {
        **CR,
        reinstated_oadown: {
            "DOI": reinstated_oadown,
            "updated-by": [
                {"DOI": "10.1000/n1", "type": "retraction", "updated": {"date-time": "2025-01-01T00:00:00Z"}},
                {"DOI": "10.1000/n2", "type": "reinstatement", "updated": {"date-time": "2026-01-01T00:00:00Z"}},
            ],
        },
        retracted_crdown: cmr.CrossrefUnavailable("down"),
    }
    body = f"{reinstated_oadown}\tlines 1\n{retracted_crdown}\tlines 2\n{CRDOWN}\tlines 3\n"
    report, _ = report_for(tmp_path, body, oa=oa_table, cr=cr_table)
    assert report["state"] == "partial"
    en = cmr.render(report, "en")
    zh = cmr.render(report, "zh-TW")
    for doi in (reinstated_oadown, retracted_crdown, CRDOWN):
        assert en.count(f"`{doi}`") == 1
        assert zh.count(f"`{doi}`") == 1
    assert "One index gave no verdict (not retracted in the other index; 1 DOI(s)):" in en
    assert "有一個索引未給出判定（另一個索引未見撤稿；共 1 筆）：" in zh

    # Without a not-retracted degraded DOI, the degraded section is omitted while both settled rows show the failure.
    only_settled, _ = report_for(
        tmp_path, f"{reinstated_oadown}\tlines 1\n{retracted_crdown}\tlines 2\n", oa=oa_table, cr=cr_table
    )
    settled_en = cmr.render(only_settled, "en")
    assert only_settled["state"] == "partial"
    assert "One index gave no verdict" not in settled_en
    assert settled_en.count(f"`{reinstated_oadown}`") == 1 and settled_en.count(f"`{retracted_crdown}`") == 1


def test_source_outside_the_zh_tw_text_is_ascii():
    source = SCRIPT.read_text(encoding="utf-8")
    before_zh, rest = source.split('"zh-TW": {', 1)
    _, after_zh = rest.split("\n}\n", 1)
    assert all(ord(ch) < 128 for ch in before_zh + after_zh)


# --- round 4 (#1140): OpenAlex record identity -----------------------------


def test_openalex_record_for_another_doi_is_degraded_in_the_report(tmp_path):
    oa = {**OA, CLEAN: {"id": "W2", "doi": "https://doi.org/10.9999/other", "is_retracted": True}}
    assert cmr._openalex(FakeOpenAlex(oa), CLEAN) == ({"status": "degraded"}, "degraded")
    report, _ = report_for(tmp_path, f"{CLEAN}\tlines 3\n", oa=oa)
    text = cmr.render(report)
    assert report["state"] == "partial" and report["items"][0]["status"] == "not_retracted"
    assert "Retracted (" not in text
    assert f"`{CLEAN}` (lines 3): OpenAlex unknown (unavailable or unreadable); Crossref not retracted." in text


def test_openalex_record_naming_the_requested_doi_is_accepted():
    oa = {CLEAN: {"id": "W2", "doi": "https://doi.org/10.1000/CLEAN", "is_retracted": False}}
    env, detail = cmr._openalex(FakeOpenAlex(oa), CLEAN)
    assert detail == "ok" and env["status"] == "checked"


# --- round 5 (#1140): a URL decoded once, an OpenAlex record with no DOI --


def test_a_doubly_encoded_url_is_decoded_exactly_once(tmp_path):
    # Decoded once, the path is "a%28b%29"; decoding twice would give "a(b)".
    once = "10.1000/a%28b%29"
    oa_table = {once: {"id": "W13", "doi": once, "is_retracted": False}}
    cr_table = {once: {"DOI": once}}
    (oa, cr), factory = make_clients(oa_table, cr_table)
    report = cmr.build_report(write_list(tmp_path, "https://doi.org/10.1000/a%2528b%2529\tlines 2\n"), factory)
    assert [i["doi"] for i in report["items"]] == [once] and report["state"] == "checked"
    assert oa.requests == [("/works/doi:10.1000%2Fa%2528b%2529", {"select": cmr._OA_FIELDS})]
    assert cr.requests == [("/works/10.1000%2Fa%2528b%2529", {})]


@pytest.mark.parametrize("record", [
    {"id": "W2", "is_retracted": True},
    {"id": "W2", "doi": None, "is_retracted": True},
])
def test_openalex_record_without_a_doi_is_degraded_in_the_report(tmp_path, record):
    oa = {**OA, CLEAN: record}
    assert cmr._openalex(FakeOpenAlex(oa), CLEAN) == ({"status": "degraded"}, "degraded")
    report, _ = report_for(tmp_path, f"{CLEAN}\tlines 3\n", oa=oa)
    text = cmr.render(report)
    assert report["state"] == "partial" and "Retracted (" not in text
    assert f"`{CLEAN}` (lines 3): OpenAlex unknown (unavailable or unreadable); Crossref not retracted." in text


# --- round 6 (#1140): check only; the user writes the list -----------------


def test_there_is_no_list_subcommand(tmp_path, capsys):
    manuscript = tmp_path / "m.md"
    manuscript.write_text("10.1000/a\n", encoding="utf-8")
    out = tmp_path / "out.txt"
    with pytest.raises(SystemExit) as exc:
        cmr.main(["list", "--manuscript", str(manuscript), "--out", str(out)])
    assert exc.value.code == 2 and not out.exists()
    assert "invalid choice: 'list'" in capsys.readouterr().err


@pytest.mark.parametrize("body", [f"{CLEAN}\tref 1, Section 2\n", "# nothing listed yet\n"])
def test_the_report_says_it_covers_only_the_dois_in_the_list(tmp_path, body):
    report, _ = report_for(tmp_path, body)
    en, zh = cmr.render(report, "en"), cmr.render(report, "zh-TW")
    assert (
        "This check covers only the DOIs in the list file. "
        "References not in the list, including references without a DOI, were not checked."
    ) in en
    assert "本查核只涵蓋清單檔中的 DOI；未列入清單的參考文獻，包括沒有 DOI 的參考文獻，均未查核。" in zh


def test_an_openalex_record_without_a_flag_makes_the_run_partial_and_the_row_names_openalex(tmp_path):
    oa = {**OA, CLEAN: {"id": "W2", "doi": CLEAN, "title": "No flag here"}}
    report, _ = report_for(tmp_path, f"{CLEAN}\tref 4, Section 3\n", oa=oa)
    item = report["items"][0]
    assert item["openalex"]["detail"] == "missing_flag" and item["status"] == "not_retracted"
    assert report["state"] == "partial"
    en, zh = cmr.render(report, "en"), cmr.render(report, "zh-TW")
    assert "(partial)" in en and "(complete)" not in en
    assert "One index gave no verdict (not retracted in the other index; 1 DOI(s)):" in en
    assert f"- `{CLEAN}` (ref 4, Section 3): OpenAlex unknown (flag missing); Crossref not retracted." in en
    assert "（部分）" in zh and "有一個索引未給出判定（另一個索引未見撤稿；共 1 筆）：" in zh


def test_a_verdict_from_crossref_alone_is_listed_as_crossref_only(tmp_path):
    oa = {k: v for k, v in OA.items() if k != CLEAN}  # OpenAlex has no record for CLEAN
    report, _ = report_for(tmp_path, f"{CLEAN}\tref 7\n{DATACITE}\tref 8\n", oa=oa)
    items = {i["doi"]: i for i in report["items"]}
    assert items[CLEAN]["crossref_only"] and not items[CLEAN]["openalex_only"]
    assert items[CLEAN]["status"] == "not_retracted" and not items[DATACITE]["crossref_only"]
    en = cmr.render(report)
    assert "Crossref-only verdicts (OpenAlex has no record; 1 DOI(s)):" in en
    assert f"- `{CLEAN}` (ref 7): OpenAlex unknown (no record); Crossref not retracted." in en
    assert en.split("Crossref-only verdicts")[1].count("`") == 2  # only CLEAN is in that section
    assert "僅依 Crossref 判定（OpenAlex 查無紀錄；共 1 筆）：" in cmr.render(report, "zh-TW")


def test_a_list_line_without_a_note_says_no_note_was_given(tmp_path):
    report, _ = report_for(tmp_path, f"{RETRACTED}\n")
    assert f"- `{RETRACTED}` (no note given): OpenAlex retracted" in cmr.render(report)
    assert f"- `{RETRACTED}` (未提供備註): OpenAlex 已撤稿" in cmr.render(report, "zh-TW")


COMBO = "10.1000/combo"
_OA_RESULTS = {
    "unavailable": cmr.OpenAlexUnavailable("down"),
    "unreadable body": ["x"],
    "another work": {"id": "W", "doi": "10.9999/other", "is_retracted": False},
    "no doi": {"id": "W", "is_retracted": False},
    "no record": {},
    "no flag": {"id": "W", "doi": COMBO},
    "not retracted": {"id": "W", "doi": COMBO, "is_retracted": False},
    "retracted": {"id": "W", "doi": COMBO, "is_retracted": True},
}
_CR_RESULTS = {
    "unavailable": cmr.CrossrefUnavailable("down"),
    "unreadable message": "junk",
    "another work": {"DOI": "10.9999/other"},
    "no record": None,
    "not retracted": {"DOI": COMBO},
    "retracted": {"DOI": COMBO, "updated-by": [_notice()]},
    "reinstated": {"DOI": COMBO, "updated-by": [
        {"DOI": "10.1000/n1", "type": "retraction", "updated": {"date-time": "2025-01-01T00:00:00Z"}},
        {"DOI": "10.1000/n2", "type": "reinstatement", "updated": {"date-time": "2026-01-01T00:00:00Z"}},
    ]},
}
_OA_NO_VERDICT = {"unavailable", "unreadable body", "another work", "no doi", "no flag"}
_CR_NO_VERDICT = {"unavailable", "unreadable message", "another work"}


@pytest.mark.parametrize("oa_key", list(_OA_RESULTS))
@pytest.mark.parametrize("cr_key", list(_CR_RESULTS))
def test_every_combination_of_index_results_names_the_doi_unless_both_read_it_as_not_retracted(
    tmp_path, oa_key, cr_key
):
    report, _ = report_for(
        tmp_path, f"{COMBO}\tref 1\n", oa={COMBO: _OA_RESULTS[oa_key]}, cr={COMBO: _CR_RESULTS[cr_key]}
    )
    item = report["items"][0]
    text = cmr.render(report)
    rows = [line for line in text.splitlines() if f"`{COMBO}`" in line]
    # A DOI goes unnamed only when both indexes read it and neither reports a retraction.
    assert (not rows) == (oa_key == "not retracted" and cr_key == "not retracted")
    # An index with no verdict, or no verdict at all, makes the run partial, and only then.
    no_verdict = oa_key in _OA_NO_VERDICT or cr_key in _CR_NO_VERDICT
    assert (report["state"] == "partial") == (no_verdict or item["status"] == "unknown")
    assert ("(partial)" in text) == (report["state"] == "partial")
    # Every row that names the DOI also names an index that gave no verdict.
    for row in rows:
        if oa_key in _OA_NO_VERDICT:
            assert "OpenAlex unknown (" in row
        if cr_key in _CR_NO_VERDICT:
            assert "Crossref unknown (" in row


# --- round 7 (#1140): check --dry-run ---------------------------------------

DRY_LIST = (
    "# the user's list\n"
    "10.1000/abc,Smith2020 p.3\n"  # a DOI may contain a comma, so the note is not split off at it
    f"{CLEAN}\tref 2\n"
    "https://doi.org/10.1000/CLEAN?ref=x#top\tref 3\n"  # the same DOI as line 3 once normalized
    "not a doi\n"
    "https://doi.org/10.1000/a%2Fb\tref 5\n"
    f"{RETRACTED}\n"
)


def test_dry_run_creates_and_calls_no_client(tmp_path, capsys, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("a dry run must not create or call a client")

    monkeypatch.setattr(cmr, "OpenAlexClient", forbidden)
    monkeypatch.setattr(cmr, "CrossrefClient", forbidden)
    path = write_list(tmp_path, DRY_LIST)
    assert cmr.main(["check", "--list", str(path), "--dry-run"]) == 0
    assert cmr.main(["check", "--list", str(path), "--dry-run"], clients=forbidden) == 0
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("lang", cmr.LANGS)
def test_dry_run_prints_exactly_the_dois_check_looks_up_then_the_unread_lines(tmp_path, capsys, lang):
    path = write_list(tmp_path, DRY_LIST)
    assert cmr.main(["check", "--list", str(path), "--dry-run", "--lang", lang]) == 0
    printed = capsys.readouterr().out
    (oa, cr), factory = make_clients(OA, CR)
    assert cmr.main(["check", "--list", str(path), "--lang", lang], clients=factory) == 0
    report = capsys.readouterr().out
    dois, _, unread = printed.rstrip("\n").partition("\n\n")
    assert dois.split("\n") == oa.calls == cr.calls
    assert oa.calls == ["10.1000/abc,smith2020", CLEAN, "10.1000/a/b", RETRACTED]
    assert "ref 2" not in printed and "p.3" not in printed
    t = cmr._TEXT[lang]
    assert unread == f"{t['invalid']}\n{t['invalid_row'].format(line=5)}"
    assert unread in report


# --- maintainer fix on top of f273c0e (#1140): what ends a list line ----------


@pytest.mark.parametrize("sep", ["\f", "\v", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
def test_a_line_break_character_inside_a_note_does_not_start_a_new_line(tmp_path, capsys, sep):
    # LF, CRLF and a lone CR each end one line; line 3 is unreadable, so its number shows how lines were counted.
    body = f"{CLEAN}\tsee proof{sep}10.9999/in-note appendix\n{RETRACTED}\r\nnot a doi\r{DATACITE}\n"
    path = tmp_path / "dois.txt"
    path.write_bytes(body.encode("utf-8"))  # exact bytes: write_text would turn "\n" into "\r\n" on Windows
    (oa, cr), factory = make_clients(OA, CR)
    report = cmr.build_report(path, factory)
    assert oa.calls == cr.calls == [CLEAN, RETRACTED, DATACITE]
    assert report["invalid"] == [3]
    assert cmr.main(["check", "--list", str(path), "--dry-run"]) == 0
    t = cmr._TEXT["en"]
    assert capsys.readouterr().out == (
        f"{CLEAN}\n{RETRACTED}\n{DATACITE}\n\n{t['invalid']}\n{t['invalid_row'].format(line=3)}\n"
    )
