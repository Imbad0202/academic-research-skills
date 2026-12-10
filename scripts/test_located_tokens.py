"""Tests for scripts/_located_tokens.py, the grammar shared by the revision
token audit (#570) and the planned argument-map extraction (#1244).

All text is synthetic. The audit's own behaviour is pinned by
scripts/test_check_revision_token_conservation.py.
"""
from __future__ import annotations

import json
from collections import Counter

import pytest

from scripts import _located_tokens as lt
from scripts import check_revision_token_conservation as conservation

SAMPLES = [
    "We surveyed 1,204 students (Li & Chen, 2023); 61.5% replied [3, 4].",
    "Smith et al. (2019) found β = -0.45, CI [-0.45, 0.12], and 6.02e23 particles.",
    "共612名學生 <!--ref:wang2021 ok--> <!--anchor:page:14--> responded in 2024.",
    "Range 0.58-0.92 for Model-A7 and H2; see [12] and Okonkwo and Vidal (2021).",
    "ｆｕｌｌｗｉｄｔｈ １２３ and an en–dash 3–5.",
]


# Counts from the token audit as it was before the grammar moved (commit 9dab648d),
# in the order it returned them. Frozen here so that a change to the shared
# grammar cannot pass by changing both sides of a comparison at once.
OLD_COUNTS = [
    ([("1,204", 1), ("2023", 1), ("61.5%", 1), ("3", 1), ("4", 1)], [("[3, 4]", 1), ("(Li & Chen, 2023)", 1)]),
    ([("2019", 1), ("-0.45", 2), ("0.12", 1), ("6.02e23", 1)], [("Smith et al. (2019)", 1)]),
    ([("612", 1), ("2024", 1)], [("ref:wang2021", 1), ("anchor:page:14", 1)]),
    ([("0.58", 1), ("0.92", 1), ("12", 1), ("2021", 1)], [("[12]", 1), ("Okonkwo and Vidal (2021)", 1)]),
    ([("123", 1), ("3", 1), ("5", 1)], []),
]
MIXED = "[3] <!--ref:x--> Smith <!--c--> (2020) and <!--ref:y LOW-WARN--> 7."
ANCHOR_FIRST = "<!--anchor:page:2--> [3] (Li, 2020) <!--ref:z--> 5"


@pytest.mark.parametrize("text,expected", zip(SAMPLES, OLD_COUNTS))
def test_counts_equal_the_frozen_old_values(text, expected):
    """#570. Rejects: the shared grammar changing what the revision token audit counts, or its order. Does not show: correctness of the grammar."""
    numbers, citations = expected
    assert list(lt.extract_numbers(text).items()) == numbers
    assert list(lt.extract_citation_tokens(text).items()) == citations


def test_mixed_markers_keep_the_old_order_and_audit_output():
    """#570. Rejects: a different category order for markers, brackets and author-year, and a changed audit result. Does not show: other inputs."""
    assert list(lt.extract_numbers(MIXED).items()) == [("3", 1), ("2020", 1), ("7", 1)]
    assert list(lt.extract_citation_tokens(MIXED).items()) == [("ref:x", 1), ("ref:y", 1), ("[3]", 1), ("Smith (2020)", 1)]
    # Compared as JSON text, so the order of keys is pinned too.
    assert json.dumps(conservation.audit_pair("A 3 [1] <!--ref:a-->", "A 4 [2] <!--ref:b-->")) == json.dumps({
        "numbers_delta": {"removed": {"3": 1, "1": 1}, "added": {"4": 1, "2": 1}},
        "citations_delta": {"removed": {"ref:a": 1, "[1]": 1}, "added": {"ref:b": 1, "[2]": 1}},
        "protected_terms_delta": {"removed": {}, "added": {}},
        "conserved": False,
    })


@pytest.mark.parametrize("text", SAMPLES + [MIXED, ANCHOR_FIRST])
def test_located_matches_equal_the_counts_used_before(text):
    """#1244. Rejects: the shared grammar counting differently from the token audit it replaced. Does not show: correctness of the grammar itself."""
    assert Counter(t.token for t in lt.located_numbers(text)) == lt.extract_numbers_signed(text)
    assert Counter(t.token for t in lt.located_citations(text)) == lt.extract_citation_tokens(text)


@pytest.mark.parametrize("text", ["z≤-0.45 and y≥−2", "p≈-1, q≠–3"])
def test_located_numbers_keep_the_sign_after_a_comparison_sign(text):
    """#1244. Rejects: the located numbers losing the sign the signed count keeps. Does not show: the audit."""
    assert Counter(t.token for t in lt.located_numbers(text)) == lt.extract_numbers_signed(text)
    assert all(t.token.startswith("-") for t in lt.located_numbers(text))
    for t in lt.located_numbers(text):  # the offset is the sign's
        assert lt.normalize_text(text)[t.offset:t.offset + len(t.token)] == t.token


def test_located_signed_numbers_by_value():
    """#1244. Rejects: the sign rule stopping after the first signed number. Does not show: other signs."""
    assert [tuple(t) for t in lt.located_numbers("z≤-0.45 and y≥−2")] == [("-0.45", 2), ("-2", 14)]


def test_anchor_before_ref_keeps_the_old_category_order():
    """#570. Rejects: citation keys ordered by position instead of by category (refs, anchors, brackets, author-year). Values frozen from the old code. Does not show: other inputs."""
    assert list(lt.extract_numbers(ANCHOR_FIRST).items()) == [("3", 1), ("2020", 1), ("5", 1)]
    assert list(lt.extract_citation_tokens(ANCHOR_FIRST).items()) == [
        ("ref:z", 1), ("anchor:page:2", 1), ("[3]", 1), ("(Li, 2020)", 1)]


# Each match with its offset in the folded text (NFKC plus dash folding). Checked by
# hand against the folded text. A repeated value keeps its own offset, a digit inside a
# longer number is not reported there, and a citation written across a comment is
# reported at its first character with the comment removed from its token.
LOCATED = [
    (SAMPLES[0], [("1,204", 12), ("2023", 39), ("61.5%", 46), ("3", 61), ("4", 64)],
     [("(Li & Chen, 2023)", 27), ("[3, 4]", 60)]),
    (SAMPLES[1], [("2019", 14), ("-0.45", 30), ("-0.45", 41), ("0.12", 48), ("6.02e23", 59)],
     [("Smith et al. (2019)", 0)]),
    (SAMPLES[2], [("612", 1), ("2024", 66)], [("ref:wang2021", 8), ("anchor:page:14", 31)]),
    (SAMPLES[3], [("0.58", 6), ("0.92", 11), ("12", 42), ("2021", 69)],
     [("[12]", 41), ("Okonkwo and Vidal (2021)", 50)]),
    (SAMPLES[4], [("123", 10), ("3", 29), ("5", 31)], []),
    (MIXED, [("3", 1), ("2020", 33), ("7", 65)],
     [("[3]", 0), ("ref:x", 4), ("Smith (2020)", 17), ("ref:y", 43)]),
    (ANCHOR_FIRST, [("3", 22), ("2020", 30), ("5", 49)],
     [("anchor:page:2", 0), ("[3]", 21), ("(Li, 2020)", 25), ("ref:z", 36)]),
    # A repeated citation keeps its own offset.
    ("[1] [1] <!--ref:x--> <!--ref:x-->", [("1", 1), ("1", 5)],
     [("[1]", 0), ("[1]", 4), ("ref:x", 8), ("ref:x", 21)]),
    # One character that folds into two: offsets count the folded text "fi 7 [1]",
    # where the raw text would give 2 and 4.
    ("\ufb01 \uff17 [\uff11]", [("7", 3), ("1", 6)], [("[1]", 5)]),
]


@pytest.mark.parametrize("text,numbers,citations", LOCATED)
def test_located_tokens_and_offsets(text, numbers, citations):
    """#1244. Rejects: a wrong offset, two matches of one value at one offset, and a match out of position order. Does not show: other inputs."""
    assert [tuple(t) for t in lt.located_numbers(text)] == numbers
    assert [tuple(t) for t in lt.located_citations(text)] == citations
