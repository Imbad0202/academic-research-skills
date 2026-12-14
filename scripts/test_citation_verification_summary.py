#!/usr/bin/env python3
"""Tests for citation_verification_summary — schema + reducer (Delta 4).

Spec: docs/design/2026-05-21-v3.10-182-promote-citation-gate-spec.md §2 Delta 4
+ §0(4a) / INVARIANT C-V6(a) (narrowed-false).

This file covers BOTH the JSON-Schema (this section) and the Python reducer
(the ReduceLookupVerified section). The reducer is the single source of truth
for lookup_verified; run_evals.py imports it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

SCHEMA_PATH = (
    REPO_ROOT / "shared" / "contracts" / "passport"
    / "citation_verification_summary.schema.json"
)


@pytest.fixture(scope="module")
def schema():
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def validator(schema):
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _entry(**overrides):
    # Production-shaped: all four resolver keys present (the summary contract is
    # fully-populated; absent != skipped). crossref matched, the rest skipped.
    base = {
        "citation_key": "vaswani2017",
        "ref_slug": "vaswani-2017-attention",
        "lookup_verified": "true",
        "anchor_present": True,
        "verification_timestamp": "2026-06-04T12:00:00Z",
        "resolver_outcomes": {
            "crossref": {"status": "matched", "queried_by": "id",
                         "response_summary": None},
            "openalex": {"status": "skipped", "queried_by": None,
                         "response_summary": None},
            "semantic_scholar": {"status": "skipped", "queried_by": None,
                                 "response_summary": None},
            "arxiv": {"status": "skipped", "queried_by": None,
                      "response_summary": None},
        },
    }
    base.update(overrides)
    return base


def _full_ro(**overrides):
    """All four resolver keys, default skipped/null; override individual ones."""
    ro = {r: {"status": "skipped", "queried_by": None, "response_summary": None}
          for r in ("crossref", "openalex", "semantic_scholar", "arxiv")}
    ro.update(overrides)
    return ro


# ---------- Schema self-consistency ----------


def test_schema_is_valid_draft_2020_12(schema):
    Draft202012Validator.check_schema(schema)


def test_minimal_valid_entry(validator):
    assert list(validator.iter_errors(_entry())) == []


@pytest.mark.parametrize(("reason", "agency", "valid"), [
    ("registration_unavailable", None, True),
    ("registration_unavailable", "Crossref", False),
    ("doi_not_registered", None, True),
    ("doi_not_registered", "JaLC", False),
    ("index_managed", "cRoSsReF", True),
    ("index_managed", "DataCite", False),
    ("unsupported_agency", "EIDR", True),
    ("unsupported_agency", "jAlC", False),
    ("unsupported_agency", "CROSSREF", False),
    ("unsupported_agency", None, False),
    ("unsupported_agency", " \t\n", False),
    ("metadata_unavailable", "DATACITE", True),
    ("metadata_unavailable", "Crossref", False),
    ("matched", "JaLC", True),
    ("matched", "EIDR", False),
    ("author_unconfirmed", "DataCite", True),
    ("author_unconfirmed", None, False),
    ("title_inconclusive", "JaLC", True),
    ("title_inconclusive", "EIDR", False),
    ("doi_mismatch", "DataCite", True),
    ("doi_mismatch", None, False),
])
def test_authority_reason_requires_consistent_agency(validator, reason, agency, valid):
    from citation_verification_summary import reduce_lookup_verified

    evidence = {"doi": "10.5555/a", "agency": agency, "reason": reason,
                "index_doi_match": False}
    entry = _entry(doi_authority=evidence)
    entry["lookup_verified"] = reduce_lookup_verified(entry["resolver_outcomes"], evidence)
    assert validator.is_valid(entry) is valid


@pytest.mark.parametrize(("overrides", "valid"), [
    ({}, False),
    ({"arxiv": {"status": "matched", "queried_by": "id"}}, False),
    ({"crossref": {"status": "matched", "queried_by": "title"}}, False),
    ({"openalex": {"status": "matched", "queried_by": "id"}}, True),
    ({"semantic_scholar": {"status": "matched", "queried_by": "id"}}, False),
    ({"semantic_scholar": {"status": "matched", "queried_by": "id", "matched_by": "title"}}, False),
    ({"semantic_scholar": {"status": "matched", "queried_by": "id", "matched_by": "doi"}}, True),
])
def test_authority_index_doi_match_requires_an_id_keyed_index_match(validator, overrides, valid):
    evidence = {"doi": "10.5555/a", "agency": "JaLC", "reason": "title_inconclusive",
                "index_doi_match": True}
    entry = _entry(resolver_outcomes=_full_ro(**overrides), doi_authority=evidence)
    assert validator.is_valid(entry) is valid


def test_s2_doi_match_requires_authority_index_doi_match(validator):
    s2 = {"status": "matched", "queried_by": "id", "matched_by": "doi"}
    evidence = {"doi": "10.5555/a", "agency": "DataCite", "reason": "matched",
                "index_doi_match": False}
    entry = _entry(resolver_outcomes=_full_ro(semantic_scholar=s2), doi_authority=evidence)
    assert not validator.is_valid(entry)
    evidence["index_doi_match"] = True
    validator.validate(entry)


@pytest.mark.parametrize(("doi", "valid"), [
    ("10.5281", False),
    ("10.1234.56/a", True),
])
def test_authority_non_registration_requires_full_doi(validator, doi, valid):
    evidence = {"doi": doi, "agency": None, "reason": "doi_not_registered",
                "index_doi_match": False}
    assert validator.is_valid(_entry(doi_authority=evidence, lookup_verified="false")) is valid


def test_lookup_verified_enum_is_three_class(validator):
    assert any(validator.iter_errors(_entry(lookup_verified="maybe")))
    # The string "true" not a boolean — guard against boolean coercion.
    assert any(validator.iter_errors(_entry(lookup_verified=True)))


def test_required_fields_enforced(validator):
    for field in ("citation_key", "ref_slug", "lookup_verified",
                  "anchor_present", "verification_timestamp", "resolver_outcomes"):
        bad = _entry()
        del bad[field]
        assert any(validator.iter_errors(bad)), f"{field} must be required"


def test_verification_timestamp_never_null(validator):
    assert any(validator.iter_errors(_entry(verification_timestamp=None)))


def test_resolver_outcome_status_enum(validator):
    # status enum exercised with a coherent queried_by per status (ran→id,
    # skipped/unreachable→null), against the full four-resolver shape.
    for s, q, verdict in (("matched", "id", "true"), ("unmatched", "id", "false"),
                          ("unreachable", None, "unresolvable"), ("skipped", None, "unresolvable")):
        e = _entry(lookup_verified=verdict, resolver_outcomes=_full_ro(
            crossref={"status": s, "queried_by": q, "response_summary": None}))
        assert list(validator.iter_errors(e)) == [], s
    bad = _entry(resolver_outcomes=_full_ro(crossref={
        "status": "bogus", "queried_by": "id", "response_summary": None}))
    assert any(validator.iter_errors(bad))


def test_resolver_outcome_queried_by_enum(validator):
    """queried_by ∈ {id, title, null} — the C-V6(a) ID-keyed signal. (Status is
    'unmatched' so id/title are both coherent; null is rejected by the
    status-dependent rule, covered separately.)"""
    for q, verdict in (("id", "false"), ("title", "unresolvable")):
        e = _entry(lookup_verified=verdict, resolver_outcomes=_full_ro(
            crossref={"status": "unmatched", "queried_by": q,
                      "response_summary": None}))
        assert list(validator.iter_errors(e)) == [], repr(q)
    bad = _entry(resolver_outcomes=_full_ro(crossref={
        "status": "unmatched", "queried_by": "doi", "response_summary": None}))
    assert any(validator.iter_errors(bad)), "queried_by must reject 'doi' (use 'id')"


def test_resolver_outcomes_closed_to_four_resolvers(validator):
    bad = _entry(resolver_outcomes={"scopus": {
        "status": "matched", "queried_by": "id", "response_summary": None}})
    assert any(validator.iter_errors(bad)), "unknown resolver must be rejected"


def test_resolver_outcomes_requires_all_four_resolver_keys(validator):
    """The summary contract is fully-populated: all four resolver keys must be
    present (each carrying its own status, incl. 'skipped'), so a consumer never
    has to disambiguate 'absent key' from 'resolver did not run'. A partial
    resolver_outcomes object is a contract violation."""
    bad = _entry(resolver_outcomes={"crossref": {
        "status": "matched", "queried_by": "id", "response_summary": None}})
    assert any(validator.iter_errors(bad)), "must require all 4 resolver keys"


def test_resolver_outcome_requires_queried_by(validator):
    """queried_by is the load-bearing C-V6(a) signal; making it optional lets a
    producer emit an ambiguous unmatched that silently reduces to unresolvable
    instead of false. It must be required (value may be null for skipped /
    pure-unreachable)."""
    bad_ro = {r: {"status": "skipped", "queried_by": None,
                  "response_summary": None}
              for r in ("crossref", "openalex", "semantic_scholar", "arxiv")}
    # drop queried_by from one outcome
    del bad_ro["crossref"]["queried_by"]
    bad = _entry(lookup_verified="unresolvable", resolver_outcomes=bad_ro)
    assert any(validator.iter_errors(bad)), "queried_by must be required"


def test_matched_and_unmatched_require_non_null_queried_by(validator):
    """status ∈ {matched, unmatched} demands queried_by ∈ {id, title} — a ran
    resolver always knows what it keyed on. queried_by=null with a ran status is
    the exact ambiguity the narrowed-false reducer can be fooled by."""
    bad = _entry(lookup_verified="false", resolver_outcomes=_full_ro(
        crossref={"status": "unmatched", "queried_by": None,
                  "response_summary": None}))
    assert any(validator.iter_errors(bad)), \
        "unmatched with queried_by=null must be rejected"
    good = _entry(lookup_verified="false", resolver_outcomes=_full_ro(
        crossref={"status": "unmatched", "queried_by": "id",
                  "response_summary": None}))
    assert list(validator.iter_errors(good)) == []


def test_skipped_and_unreachable_require_null_queried_by(validator):
    """status ∈ {skipped, unreachable} → no meaningful query completed →
    queried_by MUST be null. A skipped row claiming queried_by=id is incoherent."""
    bad = _entry(lookup_verified="unresolvable", resolver_outcomes=_full_ro(
        crossref={"status": "skipped", "queried_by": "id",
                  "response_summary": None}))
    assert any(validator.iter_errors(bad)), \
        "skipped with queried_by=id must be rejected"
    bad2 = _entry(lookup_verified="unresolvable", resolver_outcomes=_full_ro(
        crossref={"status": "unreachable", "queried_by": "title",
                  "response_summary": None}))
    assert any(validator.iter_errors(bad2)), \
        "unreachable with non-null queried_by must be rejected"


def test_resolver_outcome_object_is_closed(validator):
    bad = _entry(resolver_outcomes={"crossref": {
        "status": "matched", "queried_by": "id", "response_summary": None,
        "extra": 1}})
    assert any(validator.iter_errors(bad))


def test_top_level_additional_properties_false(validator):
    assert any(validator.iter_errors(_entry(surprise="x")))


# ---------- reduce_lookup_verified (single source of truth, C-V6(a)) ----------


def _ro(**resolvers):
    """Build a resolver_outcomes dict. Each kwarg value is a (status, queried_by)
    tuple, or a bare status string (queried_by defaults to None)."""
    out = {}
    for name, v in resolvers.items():
        if isinstance(v, tuple):
            status, queried_by = v
        else:
            status, queried_by = v, None
        out[name] = {"status": status, "queried_by": queried_by,
                     "response_summary": None}
    return out


def test_reduce_matched_wins_true():
    from citation_verification_summary import reduce_lookup_verified
    # matched WINS even when another applicable resolver is unmatched.
    assert reduce_lookup_verified(_ro(
        crossref=("matched", "id"),
        openalex=("unmatched", "id"),
    )) == "true"


def test_reduce_id_keyed_unmatched_is_false():
    from citation_verification_summary import reduce_lookup_verified
    # ID-keyed unmatched, no matched → false (fabrication evidence, C-V6(a)).
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "id"),
        openalex=("unmatched", "id"),
    )) == "false"


def test_reduce_title_only_unmatched_is_unresolvable_NOT_false():
    """THE narrowed-false case (C-V6(a)): only title-only unmatched (no
    resolvable ID) → unresolvable, never false. This is the coverage-safe
    verdict shape, not a representative genuine-unindexed gold tuple (#250)."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "title"),
        openalex=("unmatched", "title"),
    )) == "unresolvable"


def test_reduce_mixed_id_and_title_unmatched_is_false():
    """At least one ID-keyed unmatched → false, even if others are title-only."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "id"),
        openalex=("unmatched", "title"),
    )) == "false"


def test_reduce_anti_fabrication_bias_id_unmatched_plus_unreachable():
    """3 ID-keyed unmatched + 1 unreachable → false (one outage doesn't cancel
    positive non-existence evidence). Spec Delta 4 anti-fabrication bias."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "id"),
        openalex=("unmatched", "id"),
        semantic_scholar=("unmatched", "id"),
        arxiv="unreachable",
    )) == "false"


def test_reduce_title_unmatched_plus_unreachable_is_unresolvable():
    """Partial outage whose only unmatched are title-only → unresolvable, not
    false (C-V6(a) / OQ-4 amendment)."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "title"),
        openalex="unreachable",
    )) == "unresolvable"


def test_reduce_all_unreachable_is_unresolvable():
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref="unreachable",
        openalex="unreachable",
    )) == "unresolvable"


def test_reduce_all_skipped_is_unresolvable():
    """Manual entry: all resolvers skipped → empty adjudicating set →
    unresolvable."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref="skipped",
        openalex="skipped",
        semantic_scholar="skipped",
        arxiv="skipped",
    )) == "unresolvable"


def test_reduce_skipped_excluded_matched_still_true():
    """skipped is excluded from classification; a matched among skips → true."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("matched", "id"),
        arxiv="skipped",  # arXiv skipped on a non-arXiv citation
    )) == "true"


def test_reduce_by_design_false_negative_no_id_bogus_title():
    """OQ-5 by-design FN: a fabricated citation with NO DOI/arXiv ID and only a
    bogus title resolves to unresolvable, NOT false — the acknowledged recall
    limit (a no-identifier fabrication is caught by the v3.8 audit + human
    review, not the existence gate). MUST stay unresolvable."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(_ro(
        crossref=("unmatched", "title"),
        openalex=("unmatched", "title"),
        semantic_scholar=("unmatched", "title"),
    )) == "unresolvable"


def test_reduce_empty_outcomes_is_unresolvable():
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified({}) == "unresolvable"


def test_reduce_legacy_unmatched_missing_queried_by_is_unresolvable():
    """Defensive: a legacy/partial outcome with status=unmatched but NO
    queried_by key must NOT be treated as ID-keyed. It safely reduces to
    unresolvable (the reducer keys on queried_by=='id', so a missing key is
    fail-safe-toward-not-false, never false). The schema now forbids this shape,
    but the reducer stays robust to upstream data drift."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified(
        {"crossref": {"status": "unmatched"}}) == "unresolvable"


def test_reduce_none_valued_outcome_is_ignored():
    """A None resolver value (v or {} guard) must not crash and must not be
    treated as evidence; with only a None outcome → unresolvable."""
    from citation_verification_summary import reduce_lookup_verified
    assert reduce_lookup_verified({"crossref": None}) == "unresolvable"


@pytest.mark.parametrize(("reason", "agency", "openalex", "doi_match", "expected"), [
    ("doi_not_registered", None, ("matched", "id"), True, "false"),
    ("doi_not_registered", None, ("unreachable", None), False, "false"),
    ("doi_mismatch", "DataCite", ("matched", "id"), True, "true"),
    ("doi_mismatch", "DataCite", ("unmatched", "id"), False, "unresolvable"),
    ("matched", "JaLC", ("unmatched", "id"), False, "true"),
    ("metadata_unavailable", "DataCite", ("unmatched", "id"), False, "unresolvable"),
    ("metadata_unavailable", "DataCite", ("matched", "id"), True, "true"),
    ("registration_unavailable", None, ("matched", "id"), True, "true"),
    ("registration_unavailable", None, ("unmatched", "id"), False, "false"),
    ("registration_unavailable", None, ("unmatched", "title"), False, "unresolvable"),
    ("index_managed", "Crossref", ("matched", "id"), True, "true"),
    ("index_managed", "Crossref", ("unmatched", "id"), False, "false"),
    ("author_unconfirmed", "JaLC", ("unmatched", "id"), False, "unresolvable"),
    ("title_inconclusive", "DataCite", ("matched", "title"), False, "unresolvable"),
    ("unsupported_agency", "EIDR", ("unmatched", "id"), False, "unresolvable"),
    ("unsupported_agency", "EIDR", ("matched", "id"), True, "true"),
])
def test_authority_verdict_matches_reducer(validator, reason, agency, openalex, doi_match, expected):
    from citation_verification_summary import reduce_lookup_verified

    outcomes = _full_ro(**_ro(openalex=openalex))
    evidence = {"doi": "10.5555/a", "agency": agency, "reason": reason,
                "index_doi_match": doi_match}
    assert reduce_lookup_verified(outcomes, evidence) == expected
    for verdict in ("true", "false", "unresolvable"):
        entry = _entry(resolver_outcomes=outcomes, doi_authority=evidence, lookup_verified=verdict)
        assert validator.is_valid(entry) is (verdict == expected)


@pytest.mark.parametrize(("resolvers", "expected"), [
    ({"arxiv": ("matched", "id"), "crossref": ("unmatched", "id")}, "true"),
    ({"semantic_scholar": ("unmatched", "id")}, "false"),
    ({"openalex": ("unmatched", "title")}, "unresolvable"),
    ({}, "unresolvable"),
])
def test_legacy_verdict_matches_reducer(validator, resolvers, expected):
    from citation_verification_summary import reduce_lookup_verified

    outcomes = _full_ro(**_ro(**resolvers))
    assert reduce_lookup_verified(outcomes) == expected
    for verdict in ("true", "false", "unresolvable"):
        entry = _entry(resolver_outcomes=outcomes, lookup_verified=verdict)
        assert validator.is_valid(entry) is (verdict == expected)
