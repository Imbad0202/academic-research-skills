from pathlib import Path

import pytest

GUIDE = (
    Path(__file__).resolve().parents[1]
    / "academic-paper/references/apa7_chinese_citation_guide.md"
)


@pytest.mark.parametrize(
    ("opening", "required"),
    [
        ("Author1", "Author1, & Author2 (Year). Article title."),
        ("Wang, Wu ", "(Ed.). (2023)."),
        ("Author (Year). Thesis title ", "[Unpublished master's thesis]. University name."),
        ("Author (Year). Thesis title ", "[Unpublished doctoral dissertation]. University name."),
        ("Chen, Liu (2024). ", "[Unpublished master's thesis]. National Taiwan University."),
        ("Huang, Qi (2023). ", "[Doctoral dissertation, National Chengchi University]."),
    ],
    ids=[
        "two-author-journal-template",
        "edited-book",
        "masters-template",
        "doctoral-template",
        "unpublished-example",
        "published-example",
    ],
)
def test_chinese_apa7_reference_punctuation(opening: str, required: str) -> None:
    lines = GUIDE.read_text(encoding="utf-8").splitlines()
    assert any(line.startswith(opening) and required in line for line in lines)
