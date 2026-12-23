"""Offline tests for measure_citation_existence.py (#1234)."""
from __future__ import annotations

import io
import json
import random
import sys
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import measure_citation_existence as mod  # noqa: E402

INDEXES = ("crossref", "openalex")


def http_error(url: str, code: int, body: dict) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, code, "error", None, io.BytesIO(json.dumps(body).encode()))


def fake_fetch(url: str) -> dict:
    """Made-up records in the response shape of each service."""
    host = urllib.parse.urlsplit(url).netloc
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    if host == "doi.org":
        raise http_error(url, 404, {"responseCode": 100})
    tag = "".join(ch for ch in query.get("filter") or query["resource-type-id"] if ch.isalnum())
    if host == "api.crossref.org":
        def record(i, title, date_parts=((2010,),)):
            return {"DOI": f"10.1/{tag}.{i}", "title": [title], "author": [{"family": f"Fam{tag}{i}"}],
                    "issued": {"date-parts": date_parts}}
        records = [record(i, f"Made up <i>{tag}</i> title {i}") for i in range(60)]
        unusable = [record("short", "Editorial"), record("undated", "A title with no year", [[]])]
        return {"message": {"items": unusable + records}}
    if host == "api.openalex.org":
        return {"results": [{"doi": f"https://doi.org/10.2/{tag}.{i}", "title": f"Made up {tag} title {i}",
                             "publication_year": 2011, "authorships": [{"author": {"display_name": "Ann Bo"}}]}
                            for i in range(60)]}
    return {"data": [{"attributes": {"doi": f"10.3/{i}", "titles": [{"title": f"Made up data title {i}"}],
                                     "publicationYear": 2012, "creators": [{"name": "Bo, Ann"}]}}
                     for i in range(60)]}


@pytest.fixture
def items() -> list[dict]:
    return mod.build_items(12, random.Random(1), fake_fetch)


def summary(status: str = "matched", verdict: str = "true", doi_match: bool = True) -> dict:
    outcome = {"status": status, "queried_by": "id"}
    return {"lookup_verified": verdict,
            "resolver_outcomes": {"crossref": outcome, "openalex": outcome,
                                  "semantic_scholar": {"status": "unreachable", "queried_by": None}},
            "doi_authority": {"index_doi_match": doi_match}}


class Gate:
    """Stands in for verify_citation and checks what it is given."""

    def __init__(self, items: list[dict]) -> None:
        self.items = {item["id"]: item for item in items}
        self.answers: dict[str, dict] = {}
        self.seen: list[str] = []

    def __call__(self, entry, clients, *, ref_slug, cache):
        item = self.items[ref_slug]
        assert cache is None
        assert entry == {"citation_key": ref_slug, "source_pointer": f"https://doi.org/{item['doi']}",
                         "obtained_via": "other", **{k: item[k] for k in ("title", "doi", "year", "authors")}}
        self.seen.append(ref_slug)
        return self.answers.get(ref_slug) or summary("unreachable", "unresolvable")


@pytest.fixture
def gate(items, monkeypatch) -> Gate:
    gate = Gate(items)
    monkeypatch.setattr(mod, "verify_citation", gate)
    return gate


def run(items, results, asked=INDEXES, authority=None):
    mod.run(items, results, {"doi_authority": authority}, asked)


def ids(results: Path) -> list[str]:
    return [row["id"] for row in mod.read_results(results)]


def test_each_faulty_kind_changes_only_what_its_name_says(items):
    genuine = {i["doi"]: i for i in items if i["kind"] == "genuine"}
    by_title = {i["title"]: i for i in genuine.values()}
    assert len(genuine) == 36  # 12 from Crossref, 12 non-English, 12 from DataCite
    assert len({i["id"] for i in items}) == len(items)
    assert not any(doi.endswith(("short", "undated")) for doi in genuine)
    assert all("<" not in title for title in by_title)
    for kind in mod.FAULTY_KINDS:
        made = [i for i in items if i["kind"] == kind]
        assert len(made) == len({(i["doi"], i["title"], i["year"]) for i in made}) == 12
        for item in made:
            origin = genuine.get(item["doi"])
            assert (origin is None) == (kind == "fake_doi_fake_title")
            assert (item["title"] in by_title) == (not kind.endswith("fake_title"))
            changed = {k for k in ("title", "year", "authors") if origin and item[k] != origin[k]}
            if kind == "real_doi_fake_title":
                assert changed == {"title"}
            elif kind == "wrong_year":
                assert changed == {"year"}
            elif kind == "wrong_authors":
                assert changed == {"authors"}
            elif kind == "doi_of_another_work":
                owner = by_title[item["title"]]
                assert owner["doi"] != item["doi"]
                assert (owner["year"], owner["authors"]) == (item["year"], item["authors"])


def crossref_records(titles: list[str], families: list[list[str]]) -> list[dict]:
    return [{"kind": "genuine", "stratum": "crossref_article", "title": t, "doi": f"10.1/{i}", "year": 2010,
             "authors": [{"family": f} for f in fs]} for i, (t, fs) in enumerate(zip(titles, families))]


def test_joined_titles_are_never_real_titles():
    titles = [f"{a} effects of {b}" for a in ("Health", "Economic", "Social") for b in ("noise", "light", "heat")]
    source = crossref_records([*titles, "An unrelated title about whales"], [[f"F{i}"] for i in range(10)])
    for seed in range(30):
        try:
            made = mod.make_faulty(list(source), 1, random.Random(seed), fake_fetch)
        except SystemExit:
            continue
        assert not {i["title"] for i in made if i["kind"].endswith("fake_title")} & set(titles)


def test_a_title_without_spaces_is_cut_too():
    joined = mod._splice("系友對系所教育之反應", "股權結構及現金持有率")
    assert joined == "系友對系所現金持有率"


def test_wrong_authors_share_no_family_name():
    source = crossref_records([f"Made up title number {i}" for i in range(4)],
                              [["Lee", "Bo"], ["Kim", "Lee"], ["Roe"], ["Poe"]])
    for seed in range(20):
        made = mod.make_faulty(list(source), 1, random.Random(seed), fake_fetch)
        wrong = next(i for i in made if i["kind"] == "wrong_authors")
        origin = next(g for g in source if g["doi"] == wrong["doi"])
        assert not mod._families(wrong) & mod._families(origin)


def test_too_few_different_records_stop_with_a_message():
    source = crossref_records(["Made up title one", "Made up title two"], [["Lee"], ["Lee"]])
    with pytest.raises(SystemExit, match="too few different"):
        mod.make_faulty(source, 1, random.Random(1), fake_fetch)


@pytest.mark.parametrize("raw, clean", [
    ("Use of <i>E. coli</i> in\n water", "Use of E. coli in water"),
    ("Doses for ages &lt; 5 and &gt; 65 years", "Doses for ages < 5 and > 65 years"),
])
def test_clean_removes_tags_and_keeps_comparison_signs(raw, clean):
    assert mod._clean(raw) == clean


def test_only_a_handle_not_found_answer_makes_an_invented_doi():
    with pytest.raises(SystemExit, match="no unregistered DOI"):
        mod._unregistered_doi("10.1/a", random.Random(1), lambda _url: {"responseCode": 1})
    for error in (http_error("u", 404, {}), http_error("u", 500, {"responseCode": 100})):
        def fetch(_url, error=error):
            raise error
        with pytest.raises(urllib.error.HTTPError):
            mod._unregistered_doi("10.1/a", random.Random(1), fetch)


def test_run_retries_unanswered_references_and_stops_after_five_in_a_row(items, gate, tmp_path):
    results = tmp_path / "results.jsonl"
    gate.answers["0001"] = summary()
    run(items, results)
    assert gate.seen == [f"{i:04d}" for i in range(7)]  # the answer to 0001 started the count again
    assert ids(results) == ["0001"]

    gate.seen.clear()
    gate.answers = {i["id"]: summary() for i in items}
    run(items, results)
    assert "0001" not in gate.seen
    assert sorted(ids(results)) == [i["id"] for i in items]


def test_run_measures_a_reference_again_when_its_line_was_cut_off(items, gate, tmp_path):
    results = tmp_path / "results.jsonl"
    gate.answers = {i["id"]: summary() for i in items}
    run(items[:3], results)
    results.write_text(results.read_text(encoding="utf-8")[:-10], encoding="utf-8")
    assert ids(results) == ["0000", "0001"]
    run(items[:3], results)
    assert ids(results) == ["0000", "0001", "0002"]


def test_run_refuses_to_mix_two_sets_of_indexes(items, gate, tmp_path):
    results = tmp_path / "results.jsonl"
    gate.answers = {i["id"]: summary() for i in items}
    run(items[:1], results)
    with pytest.raises(SystemExit, match="S2_API_KEY"):
        run(items, results, (*INDEXES, "semantic_scholar"))


def test_semantic_scholar_leaves_a_reference_unmeasured_only_when_asked(items, gate, tmp_path):
    gate.answers["0000"] = summary()
    run(items[:1], tmp_path / "a.jsonl", (*INDEXES, "semantic_scholar"))
    run(items[:1], tmp_path / "b.jsonl")
    assert (ids(tmp_path / "a.jsonl"), ids(tmp_path / "b.jsonl")) == ([], ["0000"])


@pytest.mark.parametrize("method, args", [("registration_agency", ("10.1/a",)), ("metadata", ("10.1/a", "DataCite"))])
@pytest.mark.parametrize("outage", [True, False])
def test_a_doi_authority_outage_is_not_a_result_and_an_empty_record_is(
        items, tmp_path, monkeypatch, method, args, outage):
    class Authority:
        def answer(self, *given):
            assert given == args
            if outage:
                raise mod.DoiAuthorityUnavailable("down")

        registration_agency = metadata = answer

    def verify(entry, clients, *, ref_slug, cache):
        if ref_slug == "0000":
            try:
                getattr(clients["doi_authority"], method)(*args)
            except mod.DoiAuthorityUnavailable:
                pass  # as the gate does
        return summary()

    monkeypatch.setattr(mod, "verify_citation", verify)
    run(items[:2], tmp_path / "r.jsonl", authority=Authority())
    assert ids(tmp_path / "r.jsonl") == (["0001"] if outage else ["0000", "0001"])


def test_report_counts_verdicts_doi_matches_and_unmeasured_references():
    items = [{"id": str(i), "kind": "doi_of_another_work", "stratum": "crossref_article"} for i in range(5)]
    items.append({"id": "9", "kind": "genuine", "stratum": "datacite_text"})
    answers = [summary(doi_match=False), summary(doi_match=False), summary(), summary("unmatched", "false", False)]
    rows = [{"id": str(i), "summary": s} for i, s in enumerate(answers)]
    kinds = mod.report(items, rows, INDEXES)["kinds"]
    assert kinds["doi_of_another_work"] == {
        "n": 4, "not_measured": 1, "lookup_verified": {"true": 3, "false": 1}, "doi_not_matched_by_any_index": 3}
    assert (kinds["genuine/datacite_text"]["n"], kinds["genuine/datacite_text"]["not_measured"]) == (0, 1)


def test_main_repeats_given_items_resumes_and_refuses_other_ones(items, gate, tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("S2_API_KEY", raising=False)
    old, out = tmp_path / "items.json", tmp_path / "new"
    old.write_text(json.dumps(items[:2]), encoding="utf-8")
    command = ["--out", str(out), "--items", str(old)]

    def verify(entry, clients, **kwargs):
        assert isinstance(clients["semantic_scholar"], mod._NoSemanticScholar)
        with pytest.raises(mod.SemanticScholarUnavailable):
            clients["semantic_scholar"].lookup_with_match_source(entry)
        return gate(entry, clients, **kwargs)

    monkeypatch.setattr(mod, "verify_citation", verify)
    gate.answers["0000"] = summary()
    assert mod.main(command) == 0
    gate.answers["0001"] = summary()
    assert mod.main(command) == 0
    assert gate.seen == ["0000", "0001", "0001"]
    assert json.loads((out / "items.json").read_text(encoding="utf-8")) == items[:2]
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["indexes_asked"] == list(INDEXES)
    assert report["kinds"]["genuine/crossref_article"]["lookup_verified"] == {"true": 2}
    assert "genuine/crossref_article" in capsys.readouterr().out

    old.write_text(json.dumps(items[:3]), encoding="utf-8")
    with pytest.raises(SystemExit):
        mod.main(command)
    (out / "items.json").unlink()
    with pytest.raises(SystemExit):
        mod.main(command)
    assert "has no items.json" in capsys.readouterr().err


def test_output_inside_the_repository_is_refused(capsys, monkeypatch):
    monkeypatch.setattr(mod, "build_items", lambda *_args: pytest.fail("not refused"))
    with pytest.raises(SystemExit):
        mod.main(["--out", str(mod.REPO_ROOT / "evals" / "run1")])
    assert "inside the repository" in capsys.readouterr().err
