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
        def record(i, title, date_parts, authors=None):
            return {"DOI": f"10.1/{tag}.{i}", "title": [title], "author": authors or [{"family": f" Fam{tag}{i} "}, {}, {"family": "  "}],
                    "issued": {"date-parts": date_parts}}
        records = [record(i, f"Made&#32;up {tag} title {i}", [[1950 + i]]) for i in range(60)]
        unusable = [record("short", "Editorial", [[2010]]), record("undated", "A title with no year", [[]]),
                    record("markup", "Growth of <i>E. coli</i> in water", [[2010]]),
                    record("less", "Doses when 0&lt;x+1 in all groups", [[2010]]),
                    record("more", "Doses when y&gt;2 in all groups", [[2010]]),
                    record("nofirst", "A title whose first author has no name", [[2010]], [{}, {"family": "Wu"}])]
        return {"message": {"items": unusable + records}}
    if host == "api.openalex.org":
        # The same first DOI in each language, in another case: a work must not be sampled twice.
        same = "SAME" if "zh" in tag else "same"
        return {"results": [{"doi": f"https://doi.org/10.2/{tag if i else same}.{i}", "title": f"系友對系所教育之反應{i}",
                             "publication_year": 2011, "authorships": [{"author": {"display_name": "Ann Bo"}}]}
                            for i in range(60)]}
    return {"data": [{"attributes": {"doi": f"10.3/{i}", "titles": [{"title": f"Made up data title {i}"}],
                                     "publicationYear": 2012,
                                     "creators": [{"familyName": " ", "name": "Bo, Ann"}]}}
                     for i in range(60)]}


@pytest.fixture
def items() -> list[dict]:
    return mod.build_items(11, random.Random(1), fake_fetch)


def summary(status: str = "matched", verdict: str = "true", doi_match: bool = True,
            down: tuple[str, ...] = ("semantic_scholar",)) -> dict:
    return {"lookup_verified": verdict,
            "resolver_outcomes": {name: {"status": "unreachable" if name in down else status}
                                  for name in (*INDEXES, "semantic_scholar")},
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
        return self.answers.get(ref_slug) or summary(verdict="unresolvable", down=INDEXES)


@pytest.fixture
def gate(items, monkeypatch) -> Gate:
    gate = Gate(items)
    monkeypatch.setattr(mod, "verify_citation", gate)
    return gate


def run(items, results, asked=INDEXES, authority=None):
    mod.run(items, results, {"doi_authority": authority}, asked)


def ids(results: Path) -> list[str]:
    return [row["id"] for row in mod.read_results(results)]


@pytest.mark.parametrize("n", [10, 11, 12, 50])
def test_strata_add_up_in_each_group(n):
    sizes = {stratum: size for stratum, _, _, size in mod.strata(n)}
    for group in ("crossref", "non_english", "datacite"):
        assert sum(size for stratum, size in sizes.items() if stratum.startswith(group)) == n
    assert min(sizes.values()) >= n // 5


def test_genuine_references_are_usable_and_sampled_once(items):
    genuine = [i for i in items if i["kind"] == "genuine"]
    sampled = {stratum: sum(g["stratum"] == stratum for g in genuine) for stratum, *_ in mod.strata(11)}
    assert sampled == {stratum: size for stratum, _, _, size in mod.strata(11)}
    assert len({g["doi"].lower() for g in genuine}) == 33
    assert not any(g["doi"].endswith(("short", "undated", "markup", "less", "more", "nofirst")) for g in genuine)
    for g in genuine:
        if g["stratum"].startswith("crossref"):
            assert g["title"].startswith("Made up ")
            assert g["authors"] == [{"family": "Fam" + g["doi"].removeprefix("10.1/").replace(".", "")}]
        else:
            assert g["doi"].startswith("10.")
            assert g["authors"] == [{"family": "Bo"}]


def test_each_faulty_kind_changes_only_what_its_name_says(items):
    genuine = {i["doi"]: i for i in items if i["kind"] == "genuine"}
    by_title = {i["title"]: i for i in genuine.values()}
    assert len({i["id"] for i in items}) == len(items)
    for kind in mod.FAULTY_KINDS:
        made = [i for i in items if i["kind"] == kind]
        assert len(made) == len({(i["doi"], i["title"], i["year"]) for i in made}) == 11
        for item in made:
            origin = genuine.get(item["doi"])
            if kind == "fake_doi_fake_title":
                assert origin is None and item["title"] not in by_title
                assert item["authors"] in [g["authors"] for g in genuine.values() if g["year"] == item["year"]]
                continue
            changed = {k for k in ("title", "year", "authors") if item[k] != origin[k]}
            if kind == "real_doi_fake_title":
                assert changed == {"title"} and item["title"] not in by_title
            elif kind == "doi_of_another_work":
                owner = by_title[item["title"]]
                assert owner["doi"] != item["doi"]
                assert (owner["year"], owner["authors"]) == (item["year"], item["authors"])
            elif kind == "wrong_year":
                assert changed == {"year"}
            else:
                assert changed == {"authors"}


def crossref_records(titles: list[str], families: list[list[str]]) -> list[dict]:
    return [{"kind": "genuine", "stratum": "crossref_article", "title": t, "doi": f"10.1/{i}", "year": 2010,
             "authors": [{"family": f} for f in fs]} for i, (t, fs) in enumerate(zip(titles, families))]


def test_joined_titles_are_never_real_titles():
    # Two halves of the first four often give another of them, or the DataCite title.
    titles = ["Health effects of noise", "Social effects of light", "HEALTH  effects of light", "Work effects of noise",
              "Whales and their songs", "Rivers in dry years", "Seven kinds of glass", "Social effects of noise"]
    source = crossref_records(titles, [[f"F{i}"] for i in range(len(titles))])
    source[-1]["stratum"] = "datacite_text"  # not joined, but a real title all the same
    real = {" ".join(title.split()).casefold() for title in titles}
    for seed in range(40):
        made = mod.make_faulty(list(source), 1, random.Random(seed), fake_fetch)
        assert not real & {" ".join(i["title"].split()).casefold() for i in made if i["kind"].endswith("fake_title")}


def test_titles_are_compared_as_the_gate_compares_them():
    # To the gate, a title with other punctuation is the same title.
    titles = ["Cost\u2013benefit\u2013risk ratios in adults", "Cost benefit risk ratios in adults", "Uptake among very young children",
              "Whales and their songs", "Rivers in dry years", "Seven kinds of glass"]
    source = crossref_records(titles, [[f"F{i}"] for i in range(len(titles))])
    joined = mod._splice(titles[0], titles[2])
    source.append({**source[0], "stratum": "datacite_text", "title": joined.replace("\u2013", " "), "doi": "10.1/d"})
    for seed in range(60):
        made = {i["kind"]: i for i in mod.make_faulty(list(source), 1, random.Random(seed), fake_fetch)}
        assert joined not in (made["fake_doi_fake_title"]["title"], made["real_doi_fake_title"]["title"])
        other = made["doi_of_another_work"]
        owner = next(g for g in source if g["doi"] == other["doi"])
        assert {other["title"], owner["title"]} != set(titles[:2])


def test_joining_gives_up_when_every_join_is_a_real_title():
    titles = [f"{a} effects of {b}" for a in ("Health", "Social", "Other") for b in ("noise", "light", "heat")]
    source = crossref_records(titles, [[f"F{i}"] for i in range(9)])
    with pytest.raises(SystemExit, match="are real titles"):
        mod.make_faulty(source, 1, random.Random(1), fake_fetch)


def test_a_title_without_spaces_is_cut_too():
    joined = mod._splice("系友對系所教育之反應", "股權結構及現金持有率")
    assert joined == "系友對系所現金持有率"


def test_wrong_authors_share_no_family_name():
    families = {"Made up title number 0": {"lee", "bo"}, "Made up title number 1": {"kim", "lee"},
                "Made up title number 2": {"roe"}, "Made up title number 3": {"poe"}}
    source = crossref_records(list(families), [["Lee", "Bo"], ["Kim", "LEE"], ["Roe"], ["Poe"]])
    for seed in range(20):
        made = mod.make_faulty(list(source), 1, random.Random(seed), fake_fetch)
        wrong = next(i for i in made if i["kind"] == "wrong_authors")
        assert families[wrong["title"]].isdisjoint(a["family"].lower() for a in wrong["authors"])


@pytest.mark.parametrize("families", [[["Lee"], ["Lee"]], [["Lee"], ["Roe"]]])
def test_too_few_different_records_stop_with_a_message(families):
    source = crossref_records(["Made up title one", "Made up title two"], families)
    with pytest.raises(SystemExit, match="too few different"):
        mod.make_faulty(source, 1, random.Random(1), fake_fetch)


def test_only_a_handle_not_found_answer_makes_an_invented_doi():
    with pytest.raises(SystemExit, match="no unregistered DOI"):
        mod._unregistered_doi("10.1/a", random.Random(1), lambda _url: {"responseCode": 1})
    for error in (http_error("u", 404, {}), http_error("u", 404, {"responseCode": 2}),
                  http_error("u", 500, {"responseCode": 100})):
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
    gate.seen.clear()
    run(items[:3], results)
    assert (gate.seen, ids(results)) == (["0002"], ["0000", "0001", "0002"])


def test_run_refuses_to_mix_two_sets_of_indexes(items, gate, tmp_path):
    results = tmp_path / "results.jsonl"
    gate.answers = {i["id"]: summary() for i in items}
    run(items[:1], results)
    with pytest.raises(SystemExit, match="S2_API_KEY"):
        run(items, results, (*INDEXES, "semantic_scholar"))


@pytest.mark.parametrize("verdict", ["true", "false", "unresolvable"])
@pytest.mark.parametrize("down, asked, measured", [
    (("semantic_scholar",), INDEXES, True),
    (("semantic_scholar",), (*INDEXES, "semantic_scholar"), False),
    (("crossref",), INDEXES, False),
    (("openalex",), INDEXES, False),
])
def test_a_reference_is_unmeasured_when_any_asked_index_is_down(items, gate, tmp_path, verdict, down, asked, measured):
    gate.answers["0000"] = summary(verdict=verdict, down=down)
    run(items[:1], tmp_path / "r.jsonl", asked)
    assert ids(tmp_path / "r.jsonl") == (["0000"] if measured else [])


def test_a_failed_write_keeps_the_finished_results(items, gate, tmp_path, monkeypatch):
    results = tmp_path / "results.jsonl"
    gate.answers = {i["id"]: summary() for i in items}
    run(items[:2], results)
    before = results.read_text(encoding="utf-8")

    def full_disk(path, text, **_kwargs):
        with path.open("w", encoding="utf-8") as f:
            f.write(text[:5])
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", full_disk)
    with pytest.raises(OSError):
        run(items[:3], results)
    assert results.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("method, args", [("registration_agency", ("10.1/a",)), ("metadata", ("10.1/a", "DataCite"))])
@pytest.mark.parametrize("answer", ["DataCite", None, "down"])
def test_a_doi_authority_outage_is_not_a_result_and_an_empty_record_is(
        items, tmp_path, monkeypatch, method, args, answer):
    def reply(called, *given):
        assert (called, given) == (method, args)
        if answer == "down":
            raise mod.DoiAuthorityUnavailable("down")
        return answer

    class Authority:
        def registration_agency(self, doi):
            return reply("registration_agency", doi)

        def metadata(self, doi, agency):
            return reply("metadata", doi, agency)

    def verify(entry, clients, *, ref_slug, cache):
        if ref_slug == "0000":
            call = getattr(clients["doi_authority"], method)
            if answer == "down":
                with pytest.raises(mod.DoiAuthorityUnavailable):
                    call(*args)
            else:
                assert call(*args) == answer
        return summary()

    monkeypatch.setattr(mod, "verify_citation", verify)
    run(items[:2], tmp_path / "r.jsonl", authority=Authority())
    assert ids(tmp_path / "r.jsonl") == (["0001"] if answer == "down" else ["0000", "0001"])


def test_report_counts_verdicts_doi_matches_and_unmeasured_references():
    items = [{"id": str(i), "kind": "doi_of_another_work", "stratum": "crossref_article"} for i in range(5)]
    items.append({"id": "9", "kind": "genuine", "stratum": "datacite_text"})
    answers = [summary(doi_match=False), summary(verdict="unresolvable"), summary(doi_match=False),
               summary("unmatched", "false", False)]
    rows = [{"id": str(i), "summary": s} for i, s in zip((9, 4, 0, 3, 1), [summary("unmatched", "false"), *answers])]
    kinds = mod.report(items, rows, INDEXES)["kinds"]
    assert kinds["doi_of_another_work"] == {
        "n": 4, "not_measured": 1, "lookup_verified": {"true": 2, "false": 1, "unresolvable": 1},
        "doi_not_matched_by_any_index": 3}
    assert kinds["genuine/datacite_text"] == {
        "n": 1, "not_measured": 0, "lookup_verified": {"false": 1}, "doi_not_matched_by_any_index": 0}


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
    assert "holds other references" in capsys.readouterr().err
    (out / "items.json").unlink()
    with pytest.raises(SystemExit):
        mod.main(command)
    assert "has no items.json" in capsys.readouterr().err


@pytest.mark.parametrize("key", [None, "a key"])
def test_main_samples_once_and_asks_semantic_scholar_only_with_a_key(items, gate, tmp_path, monkeypatch, key):
    if key:
        monkeypatch.setenv("S2_API_KEY", key)
    else:
        monkeypatch.delenv("S2_API_KEY", raising=False)
    sizes = []
    monkeypatch.setattr(mod, "build_items", lambda size, _rng: sizes.append(size) or items[:2])

    def verify(entry, clients, **kwargs):
        assert isinstance(clients["semantic_scholar"], mod._NoSemanticScholar) == (key is None)
        return gate(entry, clients, **kwargs)

    monkeypatch.setattr(mod, "verify_citation", verify)
    gate.answers = {i["id"]: summary(down=()) for i in items}
    for _ in range(2):
        assert mod.main(["--out", str(tmp_path / "run"), "--per-kind", "12"]) == 0
    assert (sizes, gate.seen) == ([12], ["0000", "0001"])
    report = json.loads((tmp_path / "run" / "report.json").read_text(encoding="utf-8"))
    assert report["indexes_asked"] == [*INDEXES, *(["semantic_scholar"] if key else [])]
    (tmp_path / "run" / "items.json").unlink()
    with pytest.raises(SystemExit):
        mod.main(["--out", str(tmp_path / "run")])


def test_main_leaves_no_half_items_file_and_no_old_report(items, gate, tmp_path, monkeypatch):
    monkeypatch.delenv("S2_API_KEY", raising=False)
    monkeypatch.setattr(mod, "build_items", lambda *_args: items[:2])
    out, write_text = tmp_path / "run", Path.write_text
    gate.answers = {i["id"]: summary() for i in items}

    def full_disk(path, text, **kwargs):
        write_text(path, text[:5], **kwargs)
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", full_disk)
        with pytest.raises(OSError):
            mod.main(["--out", str(out)])
    assert not (out / "items.json").exists()
    assert mod.main(["--out", str(out)]) == 0
    assert (out / "report.json").exists()

    def stopped(*_args):
        raise KeyboardInterrupt

    monkeypatch.setattr(mod, "run", stopped)
    with pytest.raises(KeyboardInterrupt):
        mod.main(["--out", str(out)])
    assert not (out / "report.json").exists()


@pytest.mark.parametrize("size", ["9", "501"])
def test_a_size_that_sampling_cannot_reach_is_refused(size, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mod, "build_items", lambda *_args: pytest.fail("not refused"))
    with pytest.raises(SystemExit):
        mod.main(["--out", str(tmp_path / "run"), "--per-kind", size])
    assert "10 to 500" in capsys.readouterr().err


def test_output_inside_the_repository_is_refused(capsys, monkeypatch):
    monkeypatch.setattr(mod, "build_items", lambda *_args: pytest.fail("not refused"))
    with pytest.raises(SystemExit):
        mod.main(["--out", str(mod.REPO_ROOT / "evals" / "run1")])
    assert "inside the repository" in capsys.readouterr().err
