"""Tests for scripts/_located_tokens.py, the grammar shared by the revision
token audit (#570) and the planned argument-map extraction (#1244).

All text is synthetic. The audit's own behaviour is pinned by
scripts/test_check_revision_token_conservation.py.
"""
from __future__ import annotations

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
    assert conservation.audit_pair("A 3 [1] <!--ref:a-->", "A 4 [2] <!--ref:b-->") == {
        "numbers_delta": {"removed": {"3": 1, "1": 1}, "added": {"4": 1, "2": 1}},
        "citations_delta": {"removed": {"ref:a": 1, "[1]": 1}, "added": {"ref:b": 1, "[2]": 1}},
        "protected_terms_delta": {"removed": {}, "added": {}},
        "conserved": False,
    }


@pytest.mark.parametrize("text", SAMPLES + [MIXED])
def test_located_matches_equal_the_counts_used_before(text):
    """#1244. Rejects: the shared grammar counting differently from the token audit it replaced. Does not show: correctness of the grammar itself."""
    assert Counter(t.token for t in lt.located_numbers(text)) == lt.extract_numbers(text)
    assert Counter(t.token for t in lt.located_citations(text)) == lt.extract_citation_tokens(text)


@pytest.mark.parametrize("text", SAMPLES + [MIXED])
def test_offsets_point_at_the_token_in_folded_text(text):
    """#1244. Rejects: an offset that does not point at its token. Does not show: offsets in the raw text."""
    folded = lt.normalize_text(text)
    for t in lt.located_numbers(text):
        assert folded[t.offset:t.offset + len(t.token)] == t.token
    for t in lt.located_citations(text):
        if t.token.startswith(("ref:", "anchor:")):
            assert folded[t.offset:].startswith("<!--" + t.token)
        elif "<!--" in folded[t.offset:t.offset + len(t.token) + 20]:
            # A citation written across a comment keeps its comment-free form as the token;
            # its offset points at its first character (a stated limit of the shared grammar).
            assert folded[t.offset:].startswith(t.token.split()[0])
        else:
            assert folded[t.offset:t.offset + len(t.token)] == t.token
