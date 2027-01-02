#!/usr/bin/env python3
"""Tests for the verification_gate API (Delta 5).

Spec: docs/design/2026-05-21-v3.10-182-promote-citation-gate-spec.md §2 Delta 5.

verify_citation composes the four resolvers, maps each resolver's execution to a
{status, queried_by} outcome, derives lookup_verified via the Delta 4 reducer
(narrowed-false, C-V6(a)), reads anchor_present, and stamps verification_timestamp.
Clients are dependency-injected so tests run without network.
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def _isolated_default_cache(tmp_path, monkeypatch):
    """#541: gate cache-through is default-ON (omitted-argument sentinel) — point
    every test at a per-test tmp DB so no test touches the user's real cache or
    another test's rows, and keep revalidation env-clean."""
    monkeypatch.setenv("ARS_VERIFICATION_CACHE_PATH", str(tmp_path / "gate-v.db"))
    monkeypatch.delenv("ARS_CACHE_REVALIDATE", raising=False)

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))


_DEFAULT_REF_SLUG = "vaswani-2017-attention"


def _entry(**overrides):
    # Production-shaped corpus entry: schema-valid against
    # literature_corpus_entry.schema.json (additionalProperties:False). It carries
    # NEITHER ref_slug NOR anchor — both live in writer prose and are passed to
    # verify_citation as explicit params, never read off the corpus entry. Carries
    # all five required corpus fields (citation_key/title/authors/year/source_pointer)
    # so the fixture matches the real shape the gate sees in production.
    base = {
        "citation_key": "vaswani2017",
        "title": "Attention Is All You Need",
        "authors": [{"family": "Vaswani", "given": "Ashish"}],
        "year": 2017,
        "source_pointer": "kb://refs/vaswani2017",
        "doi": "10.5555/abc",
        "obtained_via": "folder-scan",
    }
    base.update(overrides)
    return base


_PAGE_ANCHOR = {"kind": "page", "value": "1"}


def _clients(*, crossref=None, openalex=None, semantic_scholar=None, arxiv=None):
    """Build a clients dict of MagicMocks. Pass a configured mock per resolver,
    or None to get a default (all lookups miss)."""
    def default():
        m = MagicMock()
        m.doi_lookup_with_title_check.return_value = None
        m.title_search.return_value = None
        m.arxiv_id_lookup.return_value = None
        m.lookup.return_value = {"matched": False}
        return m
    return {
        "crossref": crossref or default(),
        "openalex": openalex or default(),
        "semantic_scholar": semantic_scholar or default(),
        "arxiv": arxiv or default(),
    }


# ---------- verify_citation ----------


def test_matched_yields_true_and_id_queried():
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = {"title": ["X"]}  # match
    outcome = verify_citation(_entry(), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    assert outcome["resolver_outcomes"]["crossref"]["status"] == "matched"
    assert outcome["resolver_outcomes"]["crossref"]["queried_by"] == "id"
    assert outcome["resolver_outcomes"]["crossref"]["response_summary"] is None


@pytest.mark.parametrize("resolver", ["crossref", "openalex", "semantic_scholar"])
@pytest.mark.parametrize("doi", ["10.5555/paper-a", None], ids=["doi-fallback", "title-only"])
def test_title_match_warns_after_doi_attempt(resolver, doi):
    from verification_gate import verify_citation

    entry = _entry(doi=doi, title="Title of paper B")
    clients = _clients()
    clients["doi_authority"] = MagicMock()
    clients["doi_authority"].registration_agency.return_value = "Crossref"
    index = clients[resolver]
    if resolver == "semantic_scholar":
        index.lookup_with_match_source = MagicMock(return_value=({"matched": True}, "title"))
    else:
        index.title_search.return_value = {"title": entry["title"]}

    cold = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG)
    warm = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG)

    assert cold["lookup_verified"] == warm["lookup_verified"] == "true"
    assert "cache_age_days" in warm
    lookup = index.lookup_with_match_source if resolver == "semantic_scholar" else index.title_search
    lookup.assert_called_once()  # the second result came from the cache
    result = cold["resolver_outcomes"][resolver]
    assert result == warm["resolver_outcomes"][resolver]
    assert result["status"] == "matched"
    assert result["queried_by"] == ("id" if doi else "title")
    warning = result["response_summary"]
    if doi:
        assert warning == (
            "Matched by title after DOI lookup. Check whether DOI 10.5555/paper-a "
            "belongs to 'Title of paper B'."
        )
    else:
        assert warning is None


@pytest.mark.parametrize("confirmed_by", ["index", "agency", None])
def test_title_match_does_not_warn_when_the_doi_is_confirmed(confirmed_by):
    """Crossref has no arXiv DOIs, so it finds a published preprint by title only."""
    from verification_gate import verify_citation

    entry = _entry(doi="10.48550/arxiv.1706.03762")
    clients = _clients()
    clients["crossref"].title_search.return_value = {"title": entry["title"]}
    if confirmed_by == "index":
        clients["openalex"].doi_lookup_with_title_check.return_value = {"title": entry["title"]}
    authority = clients["doi_authority"] = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = MagicMock(
        titles=[entry["title"]],
        first_author_families=["Vaswani"] if confirmed_by == "agency" else ["Kim"])

    outcome = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG, cache=None)

    crossref = outcome["resolver_outcomes"]["crossref"]
    assert (crossref["status"], crossref["queried_by"]) == ("matched", "id")
    assert (crossref["response_summary"] is None) == (confirmed_by is not None)


def test_id_keyed_unmatched_yields_false():
    from verification_gate import verify_citation
    # All resolvers miss; entry has a DOI → ID-keyed unmatched → false.
    outcome = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["lookup_verified"] == "false"
    assert outcome["resolver_outcomes"]["crossref"]["queried_by"] == "id"


def test_registered_doi_without_metadata_is_unresolvable():
    from verification_gate import verify_citation

    doi = "10.5281/zenodo.3509134"
    authority = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = None
    outcome = verify_citation(
        _entry(doi=doi), {**_clients(), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )

    assert outcome["lookup_verified"] == "unresolvable"
    authority.registration_agency.assert_called_once_with(doi)
    authority.metadata.assert_called_once_with(doi, "DataCite")
    assert outcome["doi_authority"]["reason"] == "metadata_unavailable"


@pytest.mark.parametrize(("agency", "titles", "families", "expected", "reason"), [
    ("DataCite", ("ATTENTION IS ALL YOU NEED",), ("VASWANI",), "true", "matched"),
    ("JaLC", ("研究資料", "Attention Is All You Need"), ("山田", "Vaswani"), "true", "matched"),
    ("DataCite", ("Ice cores",), ("Other",), "unresolvable", "title_inconclusive"),
    ("DataCite", ("Attention Is All You Need",), ("Other",), "unresolvable", "author_unconfirmed"),
    ("DataCite", ("Attention Is All You Need",), (), "unresolvable", "author_unconfirmed"),
    ("DataCite", ("Attention Is Not All You Need",), ("Vaswani",), "unresolvable", "title_inconclusive"),
])
def test_authority_metadata_binding(agency, titles, families, expected, reason):
    import json
    from jsonschema import Draft202012Validator
    from doi_authority_client import DoiMetadata
    from verification_gate import verify_citation

    authority = MagicMock()
    authority.registration_agency.return_value = agency
    authority.metadata.return_value = DoiMetadata(titles, families)
    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = None
    cr.title_search.return_value = {"title": ["Attention Is All You Need"]}
    outcome = verify_citation(
        _entry(), {**_clients(crossref=cr), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )

    assert outcome["lookup_verified"] == expected
    assert outcome["doi_authority"]["reason"] == reason
    assert outcome["resolver_outcomes"]["crossref"]["status"] == "matched"
    schema = REPO_ROOT / "shared/contracts/passport/citation_verification_summary.schema.json"
    Draft202012Validator(json.loads(schema.read_text(encoding="utf-8"))).validate(outcome)


@pytest.mark.parametrize(("creator_fields", "reason", "verdict"), [
    ({"sequence": 1}, "matched", "true"),
    ({"sequence": "1"}, "matched", "true"),
    ({"sequence": 2}, "author_unconfirmed", "unresolvable"),
    ({"sequence": None}, "matched", "true"),
    ({}, "matched", "true"),
])
def test_jalc_first_author_uses_explicit_creator_sequence(monkeypatch, creator_fields, reason, verdict):
    from scripts.doi_authority_client import DoiAuthorityClient
    from verification_gate import verify_citation

    entry = _entry()
    creator = {"names": [{"last_name": "Vaswani"}], **creator_fields}
    authority = DoiAuthorityClient()
    monkeypatch.setattr(authority, "_lookup_json", MagicMock(side_effect=[
        [{"DOI": entry["doi"], "RA": "JaLC"}],
        {"status": "OK", "data": {
            "doi": entry["doi"],
            "title_list": [{"title": entry["title"]}],
            "creator_list": [creator],
        }},
    ]))

    outcome = verify_citation(
        entry, {**_clients(), "doi_authority": authority}, ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )

    assert outcome["doi_authority"]["reason"] == reason
    assert outcome["lookup_verified"] == verdict


def test_jalc_japanese_only_title_preserves_openalex_doi_match():
    from doi_authority_client import DoiMetadata
    from verification_gate import verify_citation

    authority = MagicMock()
    authority.registration_agency.return_value = "JaLC"
    authority.metadata.return_value = DoiMetadata(("注意機構だけで十分である",), ("Vaswani",))
    clients = {**_clients(), "doi_authority": authority}
    clients["openalex"].doi_lookup_with_title_check.return_value = {"title": _entry()["title"]}

    outcome = verify_citation(_entry(), clients, ref_slug=_DEFAULT_REF_SLUG, cache=None)

    assert outcome["lookup_verified"] == "true"
    assert outcome["doi_authority"]["index_doi_match"] is True
    assert outcome["doi_authority"]["reason"] == "title_inconclusive"


@pytest.mark.parametrize("placeholder", ["", "-", "...", "—"])
@pytest.mark.parametrize("side", ["citation", "agency", "both"])
def test_empty_normalized_title_cannot_bind_doi(placeholder, side):
    from doi_authority_client import DoiMetadata
    from verification_gate import verify_citation

    entry = _entry()
    citation_title = placeholder if side in ("citation", "both") else entry["title"]
    agency_title = placeholder if side in ("agency", "both") else entry["title"]
    authority = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = DoiMetadata((agency_title,), ("Vaswani",))

    outcome = verify_citation(
        _entry(title=citation_title), {**_clients(), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )

    assert outcome["lookup_verified"] == "unresolvable"
    assert outcome["doi_authority"]["reason"] == "metadata_unavailable"


@pytest.mark.parametrize(("agency", "expected", "reason"), [
    (None, "false", "doi_not_registered"),
    ("EIDR", "unresolvable", "unsupported_agency"),
    ("Crossref", "true", "index_managed"),
])
def test_authority_registration_precedence(agency, expected, reason):
    from verification_gate import verify_citation

    authority = MagicMock()
    authority.registration_agency.return_value = agency
    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = None
    cr.title_search.return_value = {"title": ["Attention Is All You Need"]}
    outcome = verify_citation(
        _entry(), {**_clients(crossref=cr), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )
    assert outcome["lookup_verified"] == expected
    assert outcome["doi_authority"]["reason"] == reason
    authority.metadata.assert_not_called()


@pytest.mark.parametrize("module_path", ["doi_authority_client", "scripts.doi_authority_client"])
def test_authority_outage_preserves_index_match(monkeypatch, module_path):
    from importlib import import_module
    from verification_gate import verify_citation

    authority = import_module(module_path).DoiAuthorityClient()
    monkeypatch.setattr(authority, "_open", MagicMock(side_effect=TimeoutError("timeout")))
    metadata = MagicMock()
    monkeypatch.setattr(authority, "metadata", metadata)
    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = {"title": ["Attention Is All You Need"]}
    outcome = verify_citation(
        _entry(), {**_clients(crossref=cr), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )
    assert outcome["lookup_verified"] == "true"
    assert outcome["doi_authority"]["reason"] == "registration_unavailable"
    metadata.assert_not_called()


@pytest.mark.parametrize("overrides", [{"doi": None}, {"obtained_via": "manual"}])
def test_authority_is_not_called_without_a_doi_or_for_a_manual_entry(overrides):
    from verification_gate import verify_citation

    authority = MagicMock()
    outcome = verify_citation(
        _entry(**overrides), {**_clients(), "doi_authority": authority},
        ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )
    assert outcome["lookup_verified"] == "unresolvable"
    assert "doi_authority" not in outcome
    authority.registration_agency.assert_not_called()


def test_registered_doi_with_preexisting_cached_index_misses():
    from verification_gate import verify_citation

    entry = _entry(doi="10.5281/zenodo.3509134")
    legacy = verify_citation(entry, _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert legacy["lookup_verified"] == "false"

    authority = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = None
    clients = {**_clients(), "doi_authority": authority}
    warm = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG)
    assert "cache_age_days" in warm
    clients["semantic_scholar"].lookup.assert_not_called()
    cold = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG, cache=None)
    assert warm["lookup_verified"] == cold["lookup_verified"] == "unresolvable"
    assert warm["doi_authority"] == cold["doi_authority"]
    assert warm["resolver_outcomes"] == cold["resolver_outcomes"] == legacy["resolver_outcomes"]


@pytest.mark.parametrize("s2_doi_match", [False, True])
def test_only_doi_keyed_index_hits_bind_a_registered_doi(monkeypatch, s2_doi_match):
    from semantic_scholar_client import SemanticScholarClient
    from verification_gate import verify_citation

    authority = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = None
    s2 = SemanticScholarClient()
    doi_lookup = MagicMock(return_value={"matched": s2_doi_match, "paperId": "doi-hit"})
    monkeypatch.setattr(s2, "_lookup_by_doi", doi_lookup)
    monkeypatch.setattr(s2, "_lookup_by_title", MagicMock(return_value={
        "matched": True, "paperId": "title-hit",
    }))
    clients = {**_clients(semantic_scholar=s2), "doi_authority": authority}
    cold = verify_citation(_entry(), clients, ref_slug=_DEFAULT_REF_SLUG)
    warm = verify_citation(_entry(), clients, ref_slug=_DEFAULT_REF_SLUG)

    assert cold["lookup_verified"] == warm["lookup_verified"] == (
        "true" if s2_doi_match else "unresolvable"
    )
    assert cold["resolver_outcomes"]["semantic_scholar"]["status"] == "matched"
    assert cold["doi_authority"]["index_doi_match"] is s2_doi_match
    assert warm["doi_authority"] == cold["doi_authority"]
    doi_lookup.assert_called_once()


@pytest.mark.parametrize("instance_override", [False, True], ids=["subclass", "instance"])
def test_s2_lookup_override_keeps_gate_offline(monkeypatch, instance_override):
    from semantic_scholar_client import SemanticScholarClient
    from verification_gate import verify_citation

    class OfflineS2(SemanticScholarClient):
        def lookup(self, entry):
            return {"matched": True, "paperId": "offline"}

    if instance_override:
        s2 = SemanticScholarClient()
        monkeypatch.setattr(s2, "lookup", MagicMock(return_value={
            "matched": True, "paperId": "offline",
        }))
    else:
        s2 = OfflineS2()
    transport = MagicMock(return_value={})
    monkeypatch.setattr(s2, "_request", transport)
    outcome = verify_citation(
        _entry(), _clients(semantic_scholar=s2), ref_slug=_DEFAULT_REF_SLUG, cache=None,
    )

    transport.assert_not_called()
    assert outcome["resolver_outcomes"]["semantic_scholar"]["status"] == "matched"
    assert outcome["lookup_verified"] == "true"


def test_s2_class_lookup_patch_keeps_gate_offline(monkeypatch):
    from semantic_scholar_client import SemanticScholarClient
    from verification_gate import verify_citation

    s2 = SemanticScholarClient()
    transport = MagicMock(return_value={})
    monkeypatch.setattr(s2, "_request", transport)
    entry = _entry()
    with patch.object(SemanticScholarClient, "lookup", return_value={"matched": True}) as lookup:
        outcome = verify_citation(
            entry, _clients(semantic_scholar=s2), ref_slug=_DEFAULT_REF_SLUG, cache=None,
        )

    lookup.assert_called_once_with(entry)
    transport.assert_not_called()
    assert outcome["lookup_verified"] == "true"


@pytest.mark.parametrize(("agency", "doi_hit_verdict", "title_hit_verdict"), [
    ("DataCite", "true", "unresolvable"),
    ("Crossref", "true", "true"),
    (None, "false", "false"),
])
@pytest.mark.parametrize("s2_doi_match", [False, True])
def test_authority_check_requeries_legacy_s2_positive_without_match_source(
    tmp_path, monkeypatch, agency, doi_hit_verdict, title_hit_verdict, s2_doi_match,
):
    from contamination_signals import RESOLVER_DECISION_VERSION
    from semantic_scholar_client import SemanticScholarClient
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry()
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "semantic_scholar", query_form, {
        "matched": True, "queried_by": "id", "decision_version": RESOLVER_DECISION_VERSION,
    })
    authority = MagicMock()
    authority.registration_agency.return_value = agency
    authority.metadata.return_value = None
    s2 = SemanticScholarClient()
    doi_lookup = MagicMock(return_value={"matched": s2_doi_match, "paperId": "doi-hit"})
    monkeypatch.setattr(s2, "_lookup_by_doi", doi_lookup)
    monkeypatch.setattr(s2, "_lookup_by_title", MagicMock(return_value={
        "matched": True, "paperId": "title-hit",
    }))

    clients = {**_clients(semantic_scholar=s2), "doi_authority": authority}
    outcome = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG, cache=cache)

    doi_lookup.assert_called_once_with(entry["doi"], entry["title"])
    refreshed = cache.get(entry["citation_key"], "semantic_scholar", query_form)
    assert refreshed["matched_by"] == ("doi" if s2_doi_match else "title")
    cold = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG, cache=None)
    expected = doi_hit_verdict if s2_doi_match else title_hit_verdict
    assert outcome["lookup_verified"] == cold["lookup_verified"] == expected
    assert outcome["doi_authority"] == cold["doi_authority"]
    assert cold["doi_authority"]["index_doi_match"] is s2_doi_match
    assert outcome["resolver_outcomes"] == cold["resolver_outcomes"]
    assert cold["resolver_outcomes"]["semantic_scholar"]["matched_by"] == refreshed["matched_by"]


def test_authority_check_requeries_s2_doi_match_cached_as_title_query(tmp_path, monkeypatch):
    import json
    from jsonschema import Draft202012Validator
    from contamination_signals import RESOLVER_DECISION_VERSION
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry()
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "semantic_scholar", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "title",
        "decision_version": RESOLVER_DECISION_VERSION,
    })
    authority = MagicMock()
    authority.registration_agency.return_value = "DataCite"
    authority.metadata.return_value = None
    clients = {**_clients(), "doi_authority": authority}

    outcome = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG, cache=cache)

    clients["semantic_scholar"].lookup.assert_called_once_with(entry)
    assert outcome["doi_authority"]["index_doi_match"] is False
    assert outcome["lookup_verified"] == "unresolvable"
    schema = REPO_ROOT / "shared/contracts/passport/citation_verification_summary.schema.json"
    Draft202012Validator(json.loads(schema.read_text(encoding="utf-8"))).validate(outcome)


def test_title_only_unmatched_yields_unresolvable():
    from verification_gate import verify_citation
    # No DOI → title-only unmatched everywhere → unresolvable (C-V6(a)).
    outcome = verify_citation(_entry(doi=None), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["lookup_verified"] == "unresolvable"
    assert outcome["resolver_outcomes"]["crossref"]["queried_by"] == "title"


def test_resolver_outage_is_unreachable():
    from verification_gate import verify_citation
    from crossref_client import CrossrefUnavailable

    cr = MagicMock()
    cr.doi_lookup_with_title_check.side_effect = CrossrefUnavailable("down")
    # other three also miss (id-keyed) → false stands (anti-fabrication bias).
    outcome = verify_citation(_entry(), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["resolver_outcomes"]["crossref"]["status"] == "unreachable"
    assert outcome["resolver_outcomes"]["crossref"]["queried_by"] is None
    assert outcome["lookup_verified"] == "false"


def test_all_unreachable_is_unresolvable():
    from verification_gate import verify_citation
    from crossref_client import CrossrefUnavailable
    from openalex_client import OpenAlexUnavailable
    from arxiv_client import ArxivUnavailable
    from contamination_signals import SemanticScholarUnavailable

    cr = MagicMock(); cr.doi_lookup_with_title_check.side_effect = CrossrefUnavailable("x")
    oa = MagicMock(); oa.doi_lookup_with_title_check.side_effect = OpenAlexUnavailable("x")
    s2 = MagicMock(); s2.lookup.side_effect = SemanticScholarUnavailable("x")
    ax = MagicMock(); ax.arxiv_id_lookup.side_effect = ArxivUnavailable("x")
    outcome = verify_citation(
        _entry(arxiv_id="1706.03762"),
        _clients(crossref=cr, openalex=oa, semantic_scholar=s2, arxiv=ax),
        ref_slug=_DEFAULT_REF_SLUG,
    )
    assert outcome["lookup_verified"] == "unresolvable"
    for r in ("crossref", "openalex", "semantic_scholar", "arxiv"):
        assert outcome["resolver_outcomes"][r]["status"] == "unreachable"


def test_manual_entry_all_skipped_unresolvable():
    from verification_gate import verify_citation
    outcome = verify_citation(_entry(obtained_via="manual"), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["lookup_verified"] == "unresolvable"
    for r in ("crossref", "openalex", "semantic_scholar", "arxiv"):
        assert outcome["resolver_outcomes"][r]["status"] == "skipped"


def test_arxiv_skipped_on_non_arxiv_citation():
    from verification_gate import verify_citation
    cr = MagicMock(); cr.doi_lookup_with_title_check.return_value = {"title": ["X"]}
    outcome = verify_citation(_entry(), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)  # no arxiv_id
    assert outcome["resolver_outcomes"]["arxiv"]["status"] == "skipped"


def test_anchor_present_true_for_page_kind():
    from verification_gate import verify_citation
    # anchor is an EXPLICIT param (prose-sourced, joined by ref_slug upstream).
    outcome = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG, anchor=_PAGE_ANCHOR)
    assert outcome["anchor_present"] is True


def test_anchor_present_false_for_none_kind():
    from verification_gate import verify_citation
    outcome = verify_citation(
        _entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG,
        anchor={"kind": "none", "value": None})
    assert outcome["anchor_present"] is False


def test_anchor_present_false_when_anchor_omitted():
    from verification_gate import verify_citation
    # No anchor param (the prose join found no anchor for this ref_slug) → False.
    outcome = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["anchor_present"] is False


def test_anchor_is_not_read_off_the_corpus_entry():
    """Anti-regression for the latent shape mismatch: even if a corpus entry
    erroneously carries an 'anchor' key, it MUST be ignored — anchor_present
    derives ONLY from the explicit param. This pins that we don't silently
    resurrect the entry.get('anchor') path (the anchor lives in writer prose,
    not in literature_corpus)."""
    from verification_gate import verify_citation
    e = _entry(anchor={"kind": "page", "value": "99"})  # decoy on the entry
    outcome = verify_citation(e, _clients(), ref_slug=_DEFAULT_REF_SLUG)  # no anchor param
    assert outcome["anchor_present"] is False


def test_outcome_carries_keys_and_timestamp():
    from verification_gate import verify_citation
    outcome = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    assert outcome["citation_key"] == "vaswani2017"
    assert outcome["ref_slug"] == "vaswani-2017-attention"
    assert outcome["verification_timestamp"]  # never null/empty


def test_outcome_validates_against_summary_schema():
    """The outcome must validate against citation_verification_summary.schema.

    The fixture (_entry) is schema-valid against literature_corpus_entry.schema
    (no ref_slug — additionalProperties:False), so ref_slug comes ONLY from the
    explicit param. Before #332 this passed spuriously because the fixture stuffed
    an illegal ref_slug into the entry; with a production-shaped entry it now
    actually exercises the contract (ref_slug must be a non-null string)."""
    import json
    from jsonschema import Draft202012Validator
    from verification_gate import verify_citation

    schema = json.loads((
        REPO_ROOT / "shared" / "contracts" / "passport"
        / "citation_verification_summary.schema.json"
    ).read_text(encoding="utf-8"))
    outcome = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    errors = list(Draft202012Validator(schema).iter_errors(outcome))
    assert errors == [], f"outcome must validate: {errors}"


def test_ref_slug_is_not_read_off_the_corpus_entry():
    """Anti-regression for #332: even if a corpus entry erroneously carries a
    'ref_slug' key, it MUST be ignored — the emitted ref_slug derives ONLY from
    the explicit param (the ref_slug lives in writer prose, not in
    literature_corpus, whose schema forbids the field). Pins that we don't
    resurrect the entry.get('ref_slug') path that emitted ref_slug: None on every
    schema-valid passport."""
    from verification_gate import verify_citation
    e = _entry(ref_slug="decoy-off-the-entry")  # illegal decoy on the entry
    outcome = verify_citation(e, _clients(), ref_slug="from-prose")
    assert outcome["ref_slug"] == "from-prose"


def test_corpus_fixture_is_schema_valid():
    """Guard the guard: the _entry fixture must itself validate against
    literature_corpus_entry.schema.json (the masking bug in #332 was a fixture
    that carried a field the corpus schema forbids). If this fails, the schema
    tests above are testing a shape production never sees."""
    import json
    from jsonschema import Draft202012Validator
    schema = json.loads((
        REPO_ROOT / "shared" / "contracts" / "passport"
        / "literature_corpus_entry.schema.json"
    ).read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(_entry()))
    assert errors == [], f"_entry fixture must be a valid corpus entry: {errors}"


# ---------- verify_passport ----------


def test_verify_passport_runs_each_entry():
    from verification_gate import verify_passport

    cr = MagicMock(); cr.doi_lookup_with_title_check.return_value = {"title": ["X"]}
    passport = {
        "literature_corpus": [
            _entry(citation_key="a"),
            _entry(citation_key="b", doi=None),
        ]
    }
    outcomes = verify_passport(
        passport, clients=_clients(crossref=cr),
        ref_slug_by_key={"a": "slug-a", "b": "slug-b"})
    assert len(outcomes) == 2
    assert {o["citation_key"] for o in outcomes} == {"a", "b"}
    assert {o["ref_slug"] for o in outcomes} == {"slug-a", "slug-b"}


def test_verify_passport_joins_anchors_by_ref_slug():
    """verify_passport performs the prose-marker join: a {ref_slug: anchor} map
    is threaded so each entry's anchor_present reflects ITS ref_slug's anchor.
    Entry 'a' has a page anchor; entry 'b' has none → False."""
    from verification_gate import verify_passport
    passport = {
        "literature_corpus": [
            _entry(citation_key="a"),
            _entry(citation_key="b"),
        ]
    }
    ref_slug_by_key = {"a": "slug-a", "b": "slug-b"}
    anchors = {"slug-a": _PAGE_ANCHOR}  # slug-b absent → anchor_present False
    outcomes = verify_passport(
        passport, clients=_clients(),
        ref_slug_by_key=ref_slug_by_key, anchors=anchors)
    by_key = {o["citation_key"]: o for o in outcomes}
    assert by_key["a"]["anchor_present"] is True
    assert by_key["b"]["anchor_present"] is False


def test_verify_passport_empty_corpus():
    from verification_gate import verify_passport
    assert verify_passport(
        {"literature_corpus": []}, clients=_clients(), ref_slug_by_key={}) == []
    assert verify_passport({}, clients=_clients(), ref_slug_by_key={}) == []


def test_verify_passport_raises_on_missing_join():
    """An entry whose citation_key has no joined ref_slug is a caller error: the
    summary contract requires a non-null string ref_slug, so verify_passport
    raises rather than emitting a contract-invalid summary (#332). No silent
    default to citation_key or empty string."""
    from verification_gate import verify_passport
    passport = {"literature_corpus": [_entry(citation_key="orphan")]}
    with pytest.raises(ValueError, match="orphan"):
        verify_passport(passport, clients=_clients(), ref_slug_by_key={})


def test_verify_passport_outputs_are_schema_valid():
    """End-to-end: a schema-valid passport + a proper join map produces summaries
    that ALL validate against citation_verification_summary.schema (the #332 P1
    was that the normal passport path produced schema-invalid ref_slug: None)."""
    import json
    from jsonschema import Draft202012Validator
    from verification_gate import verify_passport
    schema = json.loads((
        REPO_ROOT / "shared" / "contracts" / "passport"
        / "citation_verification_summary.schema.json"
    ).read_text(encoding="utf-8"))
    passport = {"literature_corpus": [
        _entry(citation_key="a"), _entry(citation_key="b", doi=None)]}
    outcomes = verify_passport(
        passport, clients=_clients(),
        ref_slug_by_key={"a": "slug-a", "b": "slug-b"})
    validator = Draft202012Validator(schema)
    for o in outcomes:
        errors = list(validator.iter_errors(o))
        assert errors == [], f"summary must validate: {errors}"


def _tmp_cache(tmp_path, monkeypatch):
    from verification_cache import VerificationCache
    monkeypatch.setenv("ARS_VERIFICATION_CACHE_PATH", str(tmp_path / "v.db"))
    return VerificationCache()


def test_cache_through_miss_populates_then_hit_skips_network(tmp_path, monkeypatch):
    """#541 (closes the Delta-2 forward-decl): first run with a cache populates
    it (network runs); second run with FRESH clients is served from cache and
    makes no resolver call; the fresh-hit summary carries the #541 advisory
    fields with a young age and no advisory flag."""
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    monkeypatch.delenv("ARS_CACHE_STALE_ADVISORY_DAYS", raising=False)

    first_clients = _clients()
    s1 = verify_citation(_entry(), first_clients, ref_slug=_DEFAULT_REF_SLUG,
                         cache=cache)
    assert first_clients["crossref"].doi_lookup_with_title_check.called

    second_clients = _clients()
    s2 = verify_citation(_entry(), second_clients, ref_slug=_DEFAULT_REF_SLUG,
                         cache=cache)
    second_clients["crossref"].doi_lookup_with_title_check.assert_not_called()
    second_clients["semantic_scholar"].lookup.assert_not_called()
    assert s2["lookup_verified"] == s1["lookup_verified"]
    assert s2["cache_age_days"] >= 0.0
    assert s2["cache_stale_advisory"] is False


def test_explicit_cache_none_is_the_live_opt_out():
    """EXPLICIT cache=None keeps the historical live path (no #541 fields);
    omission means default cache-through per the sentinel semantics."""
    from verification_gate import verify_citation

    s = verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG,
                        cache=None)
    assert "cache_age_days" not in s
    assert "cache_stale_advisory" not in s


def test_omitted_cache_defaults_on_and_env_drives_revalidation(tmp_path, monkeypatch):
    """#541 sentinel: omitting cache constructs the default VerificationCache
    (env-pathed) — a second omitted-arg call is served from cache; and
    ARS_CACHE_REVALIDATE=1 alone (no explicit argument) bypasses a stale row."""
    import sqlite3
    from datetime import datetime, timedelta, timezone
    from verification_gate import verify_citation
    from verification_cache import VerificationCache

    monkeypatch.setenv("ARS_VERIFICATION_CACHE_PATH", str(tmp_path / "d.db"))
    verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG)
    second = _clients()
    s = verify_citation(_entry(), second, ref_slug=_DEFAULT_REF_SLUG)
    second["crossref"].doi_lookup_with_title_check.assert_not_called()
    assert "cache_age_days" in s

    ts = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
    with sqlite3.connect(VerificationCache().path) as conn:
        conn.execute("UPDATE verification_cache SET verification_timestamp = ?", (ts,))
    monkeypatch.setenv("ARS_CACHE_REVALIDATE", "1")
    reval = _clients()
    verify_citation(_entry(), reval, ref_slug=_DEFAULT_REF_SLUG)
    assert reval["crossref"].doi_lookup_with_title_check.called


def test_malformed_typed_payload_is_a_miss_for_the_gate(tmp_path, monkeypatch):
    """#541 typed-hit validation: a current-version row with a string
    "matched" or an invalid queried_by never serves the gate (live recompute
    runs), so it cannot launder into lookup_verified."""
    from verification_gate import verify_citation
    from verification_cache import VerificationCache
    from contamination_signals import RESOLVER_DECISION_VERSION

    monkeypatch.setenv("ARS_VERIFICATION_CACHE_PATH", str(tmp_path / "m.db"))
    cache = VerificationCache()
    qf = "doi:10.5555/abc|title:Attention Is All You Need"
    for resolver in ("crossref", "openalex", "semantic_scholar"):
        cache.put("vaswani2017", resolver, qf, {
            "matched": "false", "queried_by": None,
            "decision_version": RESOLVER_DECISION_VERSION})
    clients = _clients()
    s = verify_citation(_entry(), clients, ref_slug=_DEFAULT_REF_SLUG, cache=cache)
    assert clients["crossref"].doi_lookup_with_title_check.called
    assert s["lookup_verified"] != "true"


def test_revalidate_stale_bypasses_old_rows(tmp_path, monkeypatch):
    """#541 ARS_CACHE_REVALIDATE: a hit older than the threshold is recomputed
    live (network runs again) and re-cached; without the flag the old row is
    served with the stale advisory set."""
    import sqlite3
    from datetime import datetime, timedelta, timezone
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    monkeypatch.delenv("ARS_CACHE_STALE_ADVISORY_DAYS", raising=False)

    verify_citation(_entry(), _clients(), ref_slug=_DEFAULT_REF_SLUG, cache=cache)
    ts = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
    with sqlite3.connect(cache.path) as conn:
        conn.execute("UPDATE verification_cache SET verification_timestamp = ?", (ts,))

    served = _clients()
    s = verify_citation(_entry(), served, ref_slug=_DEFAULT_REF_SLUG, cache=cache)
    served["crossref"].doi_lookup_with_title_check.assert_not_called()
    assert s["cache_stale_advisory"] is True
    assert s["cache_age_days"] > 30

    revalidated = _clients()
    s2 = verify_citation(_entry(), revalidated, ref_slug=_DEFAULT_REF_SLUG,
                         cache=cache, revalidate_stale=True)
    assert revalidated["crossref"].doi_lookup_with_title_check.called
    # rows were re-populated fresh -> no advisory (fields present only if any
    # outcome was cache-served; a full live recompute may omit them entirely)
    assert not s2.get("cache_stale_advisory", False)


@pytest.mark.parametrize("bad", [None, "", 0, 123, ["slug"], {"slug": 1}])
def test_verify_citation_rejects_non_string_or_empty_ref_slug(bad):
    """#332 hardening: ref_slug is the prose-join key that the summary schema
    requires as a non-empty string. verify_citation is the single emission point
    (verify_passport routes through it), so the contract is enforced here once:
    a non-string or empty ref_slug would stamp a summary that the caller cannot
    join to any <!--ref:slug--> marker (empty) or that fails the schema's
    type:string (non-string). Both are caller errors — raise rather than emit a
    join-broken / contract-invalid summary. Guarding at the entry also closes the
    verify_passport `is None`-only gap (it now rejects "" and non-str too)."""
    from verification_gate import verify_citation
    with pytest.raises((ValueError, TypeError)):
        verify_citation(_entry(), _clients(), ref_slug=bad)


# ---------- #1358 metadata advisories ----------


def _crossref_hit(**overrides):
    record = {
        "title": ["Attention Is All You Need"],
        "issued": {"date-parts": [[2017]]},
    }
    record.update(overrides)
    return record


def _advisory(outcome, field):
    matches = [
        a for a in outcome.get("metadata_advisories", [])
        if a["field"] == field
    ]
    assert len(matches) <= 1
    return matches[0] if matches else None


def test_metadata_year_advisory_names_field_reference_and_index():
    """#1358: a reference year that matches no year the index reports emits an
    advisory naming the field and both values; lookup_verified is unchanged."""
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2016]]})
    outcome = verify_citation(
        _entry(year=2017), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    advisory = _advisory(outcome, "year")
    assert advisory == {
        "field": "year",
        "reference_value": "2017",
        "index_value": "2016",
        "resolvers": ["crossref"],
    }


@pytest.mark.parametrize("print_online_key", ["published-print", "published-online"])
def test_metadata_year_advisory_accepts_print_or_online_year(print_online_key):
    """#1358 correction: the reference year may be the print or the online year
    of the work. Crossref reports both; either one is accepted."""
    from verification_gate import verify_citation

    cr = MagicMock()
    hit = _crossref_hit(issued={"date-parts": [[2016]]})
    hit[print_online_key] = {"date-parts": [[2017]]}
    cr.doi_lookup_with_title_check.return_value = hit
    outcome = verify_citation(
        _entry(year=2017), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") is None


def test_metadata_year_advisory_accepts_any_matched_resolvers_year():
    """Years from every matched record are accepted (Crossref online year vs
    OpenAlex publication_year), so one index being a year off is no advisory."""
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2016]]})
    oa = MagicMock()
    oa.doi_lookup_with_title_check.return_value = {
        "title": "Attention Is All You Need",
        "publication_year": 2017,
    }
    outcome = verify_citation(
        _entry(year=2017), _clients(crossref=cr, openalex=oa),
        ref_slug=_DEFAULT_REF_SLUG)

    assert _advisory(outcome, "year") is None


def test_metadata_advisories_absent_when_record_carries_no_metadata():
    """Records without year metadata (the default mocks, Semantic Scholar's
    result, a minimal record) yield no advisory rather than a guess."""
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = {"title": ["X"]}
    outcome = verify_citation(
        _entry(year=2017), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    assert "metadata_advisories" not in outcome


def test_metadata_advisory_arxiv_record():
    """arXiv facts (year) feed the same advisory path."""
    from verification_gate import verify_citation

    arxiv = MagicMock()
    arxiv.arxiv_id_lookup.return_value = {
        "title": "Attention Is All You Need",
        "year": 2016,
    }
    outcome = verify_citation(
        _entry(year=2017, arxiv_id="1706.03762"),
        _clients(arxiv=arxiv), ref_slug=_DEFAULT_REF_SLUG)

    assert _advisory(outcome, "year") == {
        "field": "year",
        "reference_value": "2017",
        "index_value": "2016",
        "resolvers": ["arxiv"],
    }


def test_metadata_advisory_survives_cache_hit(tmp_path, monkeypatch):
    """The matched-record facts are stored in the cache row, so a cache-served
    second verification still emits the same advisory without any network call."""
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2016]]})
    first = verify_citation(
        _entry(year=2017), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG,
        cache=cache)
    assert _advisory(first, "year") is not None

    second_clients = _clients()
    second = verify_citation(
        _entry(year=2017), second_clients, ref_slug=_DEFAULT_REF_SLUG,
        cache=cache)

    second_clients["crossref"].doi_lookup_with_title_check.assert_not_called()
    assert second["metadata_advisories"] == first["metadata_advisories"]


@pytest.mark.parametrize("match_facts", [
    {"years": 2017},
    {"years": "2017"},
], ids=["scalar-year", "string-year"])
def test_metadata_advisory_ignores_malformed_cached_match_facts(
    tmp_path, monkeypatch, match_facts,
):
    """#1358 regression: a malformed cached match_facts field (a scalar or
    string year) is ignored instead of raising TypeError or being iterated
    character by character."""
    from contamination_signals import RESOLVER_DECISION_VERSION
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry()
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "crossref", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": match_facts,
    })

    clients = _clients()
    outcome = verify_citation(entry, clients, ref_slug=_DEFAULT_REF_SLUG,
                              cache=cache)

    clients["crossref"].doi_lookup_with_title_check.assert_not_called()
    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") is None


def test_metadata_advisory_credits_only_resolvers_with_valid_facts(
    tmp_path, monkeypatch,
):
    """#1358 regression: a resolver whose cached facts are malformed for a
    field is not credited in that field's advisory."""
    from contamination_signals import RESOLVER_DECISION_VERSION
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry(year=2017)
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "crossref", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": {"years": ["2016"]},
    })
    cache.put(entry["citation_key"], "openalex", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": {"years": [2015]},
    })

    outcome = verify_citation(entry, _clients(), ref_slug=_DEFAULT_REF_SLUG,
                              cache=cache)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") == {
        "field": "year",
        "reference_value": "2017",
        "index_value": "2015",
        "resolvers": ["openalex"],
    }


def test_metadata_advisory_ignores_placeholder_and_full_date_cache_years(
    tmp_path, monkeypatch,
):
    """#1358 regression: a cached `match_facts` year of 0 (placeholder) or a
    full date (20170101) is not a publication year; it is ignored instead of
    credited and displayed in the advisory."""
    from contamination_signals import RESOLVER_DECISION_VERSION
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry(year=2017)
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "crossref", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": {"years": [0, 20170101]},
    })

    outcome = verify_citation(entry, _clients(), ref_slug=_DEFAULT_REF_SLUG,
                              cache=cache)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") is None


def test_metadata_advisory_reports_only_valid_cache_years(
    tmp_path, monkeypatch,
):
    """#1358 regression: a zero placeholder beside a valid year is dropped from
    the index value, and a resolver that contributes only a placeholder is not
    credited."""
    from contamination_signals import RESOLVER_DECISION_VERSION
    from verification_gate import verify_citation

    cache = _tmp_cache(tmp_path, monkeypatch)
    entry = _entry(year=2017)
    query_form = f"doi:{entry['doi']}|title:{entry['title']}"
    cache.put(entry["citation_key"], "crossref", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": {"years": [0, 2016]},
    })
    cache.put(entry["citation_key"], "openalex", query_form, {
        "matched": True, "matched_by": "doi", "queried_by": "id",
        "decision_version": RESOLVER_DECISION_VERSION,
        "match_facts": {"years": [0]},
    })

    outcome = verify_citation(entry, _clients(), ref_slug=_DEFAULT_REF_SLUG,
                              cache=cache)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") == {
        "field": "year",
        "reference_value": "2017",
        "index_value": "2016",
        "resolvers": ["crossref"],
    }


def test_metadata_year_advisory_accepts_integral_float_reference_year():
    """#1358 regression: the passport validator accepts 2017.0 as an integer
    year in YAML, so it must produce the same advisory as 2017."""
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2016]]})
    outcome = verify_citation(
        _entry(year=2017.0), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") == {
        "field": "year",
        "reference_value": "2017",
        "index_value": "2016",
        "resolvers": ["crossref"],
    }


def test_metadata_year_advisory_accepts_matching_integral_float_reference_year():
    """#1358 regression: 2017.0 matching the indexed year 2017 yields no
    advisory, just like the integer spelling."""
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2017]]})
    outcome = verify_citation(
        _entry(year=2017.0), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)

    assert outcome["lookup_verified"] == "true"
    assert _advisory(outcome, "year") is None


def test_metadata_advisory_outcome_validates_against_summary_schema():
    """The new optional array validates against the shipped summary schema."""
    import json
    from jsonschema import Draft202012Validator
    from verification_gate import verify_citation

    cr = MagicMock()
    cr.doi_lookup_with_title_check.return_value = _crossref_hit(
        issued={"date-parts": [[2016]]})
    outcome = verify_citation(
        _entry(year=2017), _clients(crossref=cr), ref_slug=_DEFAULT_REF_SLUG)
    schema = json.loads((
        REPO_ROOT / "shared" / "contracts" / "passport"
        / "citation_verification_summary.schema.json"
    ).read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(outcome))
    assert errors == [], f"summary with advisories must validate: {errors}"
