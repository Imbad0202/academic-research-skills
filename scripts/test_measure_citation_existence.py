"""Offline tests for measure_citation_existence.py (#1234)."""
from __future__ import annotations

import json
import random
import sys
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import measure_citation_existence as mod  # noqa: E402


def fake_fetch(url: str) -> dict:
    """Made-up records in the response shape of each service."""
    host = urllib.parse.urlsplit(url).netloc
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    if host == "doi.org":
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
    tag = query.get("filter") or query.get("resource-type-id")
    tag = "".join(ch for ch in tag if ch.isalnum())
    if host == "api.crossref.org":
        records = [{"DOI": f"10.1/{tag}.{i}", "title": [f"Made up <i>{tag}</i> title {i}"],
                    "author": [{"family": f"Fam{tag}{i}"}], "issued": {"date-parts": [[2010]]}}
                   for i in range(60)]
        return {"message": {"items": [{"DOI": "10.1/short", "title": ["Editorial"]}, *records]}}
    if host == "api.openalex.org":
        return {"results": [{"doi": f"https://doi.org/10.2/{tag}.{i}", "title": f"Made up {tag} title {i}",
                             "publication_year": 2011, "authorships": [{"author": {"display_name": "Ann Bo"}}]}
                            for i in range(60)]}
    return {"data": [{"attributes": {"doi": f"10.3/{i}", "titles": [{"title": f"Made up data title {i}"}],
                                     "publicationYear": 2012, "creators": [{"name": "Bo, Ann"}]}}
                     for i in range(60)]}


@pytest.fixture
def items() -> list[dict]:
    return mod.build_items(10, random.Random(1), fake_fetch)


def summary(status: str = "matched", verdict: str = "true", reason: str = "index_managed") -> dict:
    outcome = {"status": status, "queried_by": "id"}
    return {"lookup_verified": verdict,
            "resolver_outcomes": {"crossref": outcome, "openalex": outcome,
                                  "semantic_scholar": {"status": "unreachable", "queried_by": None}},
            "doi_authority": {"reason": reason, "index_doi_match": verdict == "true"}}


def test_each_faulty_kind_changes_only_what_its_name_says(items):
    genuine = {i["doi"]: i for i in items if i["kind"] == "genuine"}
    by_title = {i["title"]: i for i in genuine.values()}
    assert len({i["id"] for i in items}) == len(items)
    assert "10.1/short" not in genuine
    assert all("<" not in title for title in by_title)
    for kind in mod.FAULTY_KINDS:
        assert sum(i["kind"] == kind for i in items) == 10
    for item in items:
        origin = genuine.get(item["doi"])
        if item["kind"] == "fake_doi_fake_title":
            assert origin is None and item["title"] not in by_title
        elif item["kind"] == "real_doi_fake_title":
            assert item["title"] not in by_title
        elif item["kind"] == "doi_of_another_work":
            owner = by_title[item["title"]]
            assert owner["doi"] != item["doi"]
            assert (owner["year"], owner["authors"]) == (item["year"], item["authors"])
        elif item["kind"] == "wrong_year":
            assert item["year"] != origin["year"]
            assert (item["title"], item["authors"]) == (origin["title"], origin["authors"])
        elif item["kind"] == "wrong_authors":
            assert item["authors"] != origin["authors"]
            assert (item["title"], item["year"]) == (origin["title"], origin["year"])


def test_a_registered_doi_is_not_used_as_an_invented_one():
    with pytest.raises(SystemExit, match="no unregistered DOI"):
        mod._unregistered_doi("10.1/a", random.Random(1), lambda _url: {"responseCode": 1})


def test_run_retries_unanswered_references_and_stops_after_five_in_a_row(items, tmp_path, monkeypatch):
    results, answers, seen = tmp_path / "results.jsonl", {}, []

    def verify(entry, clients, *, ref_slug, cache):
        assert cache is None
        seen.append(ref_slug)
        return answers.get(ref_slug) or summary("unreachable", "unresolvable")

    monkeypatch.setattr(mod, "verify_citation", verify)
    answers["0000"] = summary()
    mod.run(items, results, {}, ("crossref", "openalex"))
    assert seen == [f"{i:04d}" for i in range(6)]
    assert [r["id"] for r in mod.read_results(results)] == ["0000"]

    seen.clear()
    answers.update({i["id"]: summary() for i in items})
    mod.run(items, results, {}, ("crossref", "openalex"))
    assert "0000" not in seen
    assert len(mod.read_results(results)) == len(items)


@pytest.mark.parametrize("asked, reason, expected", [
    (("crossref", "openalex"), "index_managed", []),
    (("crossref", "openalex", "semantic_scholar"), "index_managed", ["semantic_scholar"]),
    (("crossref", "openalex"), "registration_unavailable", ["doi_authority"]),
    (("crossref", "openalex"), "metadata_unavailable", []),
])
def test_only_services_that_were_asked_can_leave_a_reference_unmeasured(asked, reason, expected):
    assert mod.unanswered(summary(reason=reason), asked) == expected


def test_report_keeps_unmeasured_references_out_of_the_counts():
    items = [{"id": str(i), "kind": "wrong_year", "stratum": "crossref_article"} for i in range(3)]
    rows = [{"id": "0", "summary": summary()}, {"id": "1", "summary": summary("unmatched", "false")}]
    cell = mod.report(items, rows, ("crossref",))["kinds"]["wrong_year"]
    assert (cell["n"], cell["not_measured"]) == (2, 1)
    assert cell["lookup_verified"] == {"true": 1, "false": 1}
    assert cell["doi_not_matched_by_any_index"] == 1


def test_main_reuses_items_and_does_not_ask_semantic_scholar_without_a_key(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("S2_API_KEY", raising=False)
    item = {"id": "0000", "kind": "genuine", "stratum": "s", "title": "A made up title", "doi": "10.1/a",
            "year": 2010, "authors": [{"family": "Bo"}]}
    old = tmp_path / "items.json"
    old.write_text(json.dumps([item]), encoding="utf-8")

    def verify(entry, clients, *, ref_slug, cache):
        with pytest.raises(mod.SemanticScholarUnavailable):
            clients["semantic_scholar"].lookup_with_match_source(entry)
        return summary()

    monkeypatch.setattr(mod, "verify_citation", verify)
    out = tmp_path / "new"
    assert mod.main(["--out", str(out), "--items", str(old)]) == 0
    assert json.loads((out / "items.json").read_text(encoding="utf-8")) == [item]
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["indexes_asked"] == ["crossref", "openalex"]
    assert report["kinds"]["genuine/s"]["lookup_verified"] == {"true": 1}
    assert "genuine/s" in capsys.readouterr().out


def test_output_inside_the_repository_is_refused(capsys):
    with pytest.raises(SystemExit):
        mod.main(["--out", str(mod.REPO_ROOT / "evals" / "run1")])
    assert "inside the repository" in capsys.readouterr().err
