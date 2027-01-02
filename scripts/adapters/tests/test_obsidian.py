"""Tests for scripts/adapters/obsidian.py."""
from pathlib import Path
import json
import string
import subprocess
import sys

from jsonschema import Draft202012Validator
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
ADAPTER = REPO_ROOT / "scripts/adapters/obsidian.py"
VAULT = REPO_ROOT / "scripts/adapters/examples/obsidian/input_fixture/vault"
EXPECTED_PASSPORT = REPO_ROOT / "scripts/adapters/examples/obsidian/expected_passport.yaml"
EXPECTED_REJECTION = REPO_ROOT / "scripts/adapters/examples/obsidian/expected_rejection_log.yaml"


def _run(*args):
    return subprocess.run(
        [sys.executable, str(ADAPTER)] + list(args),
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )


def test_adapter_exists():
    assert ADAPTER.exists()


def test_happy_path(tmp_path, load_yaml, clean_timestamps):
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(VAULT), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    assert clean_timestamps(load_yaml(p)) == clean_timestamps(load_yaml(EXPECTED_PASSPORT))
    assert clean_timestamps(load_yaml(r)) == clean_timestamps(load_yaml(EXPECTED_REJECTION))


def test_missing_vault_fails_loud(tmp_path):
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(tmp_path / "nope"), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 1


def test_templates_dir_skipped(tmp_path, load_yaml):
    vault = tmp_path / "v"
    (vault / "_templates").mkdir(parents=True)
    (vault / "_templates/tmpl.md").write_text(
        "---\ncitekey: tmpl2024\ntitle: T\nauthors:\n  - family: X\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    (vault / "note.md").write_text(
        "---\ncitekey: note2024\ntitle: Real\nauthors:\n  - family: Y\nyear: 2024\n---\nbody\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    doc = load_yaml(p)
    keys = [e["citation_key"] for e in doc["literature_corpus"]]
    assert "tmpl2024" not in keys
    assert "note2024" in keys


def test_obsidian_dir_skipped(tmp_path, load_yaml):
    vault = tmp_path / "v"
    (vault / ".obsidian").mkdir(parents=True)
    (vault / ".obsidian/ignored.md").write_text(
        "---\ncitekey: skip2024\ntitle: T\nauthors:\n  - family: X\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    (vault / "real.md").write_text(
        "---\ncitekey: real2024\ntitle: R\nauthors:\n  - family: Y\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    doc = load_yaml(p)
    keys = [e["citation_key"] for e in doc["literature_corpus"]]
    assert "skip2024" not in keys
    assert "real2024" in keys


def test_convention_a_source_pointer_is_obsidian_uri(tmp_path, load_yaml):
    """source_pointer for Convention A must be an obsidian:// URI (deterministic, not file://)."""
    vault = tmp_path / "myvault"
    vault.mkdir()
    (vault / "paper.md").write_text(
        "---\ncitekey: smith2024\ntitle: A Study\nauthors:\n  - family: Smith\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    doc = load_yaml(p)
    entry = doc["literature_corpus"][0]
    assert entry["source_pointer"].startswith("obsidian://open?vault=")
    assert "myvault" in entry["source_pointer"]
    assert "paper" in entry["source_pointer"]


def test_convention_b_source_pointer_is_obsidian_uri(tmp_path, load_yaml):
    """source_pointer for Convention B (Karpathy-style) must also be obsidian:// URI."""
    vault = tmp_path / "mybvault"
    vault.mkdir()
    (vault / "jones2022review.md").write_text(
        "---\nsource: https://doi.org/10.999/abc\n---\n\n# Review of methods\n\n**Authors**: Jones, A.\n**Year**: 2022\n\nContent.\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    doc = load_yaml(p)
    entry = doc["literature_corpus"][0]
    assert entry["source_pointer"].startswith("obsidian://open?vault=")
    assert "mybvault" in entry["source_pointer"]


def test_deterministic_output(tmp_path, load_yaml, clean_timestamps):
    p1 = tmp_path / "p1.yaml"
    r1 = tmp_path / "r1.yaml"
    p2 = tmp_path / "p2.yaml"
    r2 = tmp_path / "r2.yaml"
    _run("--input", str(VAULT), "--passport", str(p1), "--rejection-log", str(r1))
    _run("--input", str(VAULT), "--passport", str(p2), "--rejection-log", str(r2))
    assert clean_timestamps(load_yaml(p1)) == clean_timestamps(load_yaml(p2))
    assert clean_timestamps(load_yaml(r1)) == clean_timestamps(load_yaml(r2))


# ---------------------------------------------------------------------------
# P1 — year coercion + authors type validation
# ---------------------------------------------------------------------------

def test_year_leading_4_digit_string_accepted(tmp_path, load_yaml):
    """Convention A: year='2024-01' (leading-year string) is accepted; year extracted as 2024."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "leading_year.md").write_text(
        "---\ncitekey: leading2024\ntitle: T\nauthors:\n  - family: Smith\nyear: '2024-01'\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert len(passport["literature_corpus"]) == 1
    assert passport["literature_corpus"][0]["year"] == 2024


def test_year_unquoted_iso_date_accepted(tmp_path, load_yaml):
    """Convention A: unquoted year: 2024-01-15 is loaded by YAML as a date; year extracted as 2024."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "date_year.md").write_text(
        "---\ncitekey: date2024\ntitle: T\nauthors:\n  - family: Smith\nyear: 2024-01-15\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert len(passport["literature_corpus"]) == 1
    assert passport["literature_corpus"][0]["year"] == 2024


def test_year_unparseable_is_rejected(tmp_path, load_yaml):
    """Convention A: year='not-a-year' (non-numeric string) must be rejected with year_unparseable."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "bad_year.md").write_text(
        "---\ncitekey: bad2024\ntitle: T\nauthors:\n  - family: Smith\nyear: 'unknown'\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) == 1
    assert rejection["rejected"][0]["reason"] == "year_unparseable"
    assert rejection["rejected"][0]["source"] == "bad_year.md"


@pytest.mark.parametrize(
    "year_line",
    ["year: true", "year: '²⁰²⁴'"],
    ids=["boolean", "superscript_digits"],
)
def test_year_non_year_value_rejected_and_run_continues(tmp_path, load_yaml, year_line):
    """#989: a boolean year and a non-ASCII digit string are rejected with
    year_unparseable; the other notes in the vault are still written."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "bad_year.md").write_text(
        f"---\ncitekey: bad2024\ntitle: T\nauthors:\n  - family: Smith\n{year_line}\n---\n",
        encoding="utf-8",
    )
    (vault / "good.md").write_text(
        "---\ncitekey: good2024\ntitle: G\nauthors:\n  - family: Lee\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    passport = load_yaml(p)
    assert [e["citation_key"] for e in passport["literature_corpus"]] == ["good2024"]
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) == 1
    assert rejection["rejected"][0]["reason"] == "year_unparseable"
    assert rejection["rejected"][0]["source"] == "bad_year.md"


@pytest.mark.parametrize(
    "year_text",
    ["٢٠٢٤", "２０２４"],
    ids=["arabic_indic", "fullwidth"],
)
def test_year_other_decimal_script_still_accepted(tmp_path, load_yaml, year_text):
    """#989 keeps accepting decimal digits that int() reads in other scripts."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "note.md").write_text(
        f"---\ncitekey: k2024\ntitle: T\nauthors:\n  - family: Smith\nyear: '{year_text}'\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    assert load_yaml(p)["literature_corpus"][0]["year"] == 2024
    assert load_yaml(r)["rejected"] == []


def test_authors_string_parsed_via_semicolon(tmp_path, load_yaml):
    """Convention A: authors as a bare string 'Smith, J; Lee, K' must be parsed into CSL list."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "str_authors.md").write_text(
        "---\ncitekey: smith2024\ntitle: A Study\nauthors: 'Smith, J; Lee, K'\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert len(passport["literature_corpus"]) == 1
    authors = passport["literature_corpus"][0]["authors"]
    assert isinstance(authors, list)
    assert authors[0]["family"] == "Smith"
    assert authors[1]["family"] == "Lee"


def test_authors_wrong_type_is_rejected(tmp_path, load_yaml):
    """Convention A: authors=42 (invalid type) must be rejected with authors_unparseable."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "bad_authors.md").write_text(
        "---\ncitekey: bad2024\ntitle: T\nauthors: 42\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) == 1
    assert rejection["rejected"][0]["reason"] == "authors_unparseable"


# ---------------------------------------------------------------------------
# P2-A — duplicate citekey disambiguation
# ---------------------------------------------------------------------------

def test_duplicate_citekey_convention_a_disambiguated(tmp_path, load_yaml):
    """Two Convention A notes with identical citekeys must both be accepted with suffix disambiguation."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "note1.md").write_text(
        "---\ncitekey: smith2024\ntitle: First Paper\nauthors:\n  - family: Smith\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    (vault / "note2.md").write_text(
        "---\ncitekey: smith2024\ntitle: Second Paper\nauthors:\n  - family: Smith\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert len(passport["literature_corpus"]) == 2
    keys = {e["citation_key"] for e in passport["literature_corpus"]}
    assert "smith2024" in keys
    assert "smith2024a" in keys


# ---------------------------------------------------------------------------
# P2-B — malformed YAML frontmatter
# ---------------------------------------------------------------------------

def test_malformed_yaml_frontmatter_rejected(tmp_path, load_yaml):
    """File starting with '---' but containing invalid YAML must be rejected, not fall through to Convention B."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "malformed.md").write_text(
        "---\nbad: [unclosed\n---\nbody content here\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) == 1
    rej = rejection["rejected"][0]
    assert rej["reason"] in ("invalid_field_format", "adapter_error")
    assert rej["source"] == "malformed.md"


# ---------------------------------------------------------------------------
# P3 — additional coverage
# ---------------------------------------------------------------------------

def test_empty_file_rejected(tmp_path, load_yaml):
    """Empty .md file must be rejected (no frontmatter, no body, no title/authors/year)."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "empty.md").write_text("", encoding="utf-8")
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) == 1


def test_empty_frontmatter_only_rejected(tmp_path, load_yaml):
    """File with only '---\\n---\\n' (empty frontmatter, no body) must be rejected."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "empty_fm.md").write_text("---\n---\n", encoding="utf-8")
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []


def test_source_pointer_url_encoding_for_spaces(tmp_path, load_yaml):
    """Vault name and filename with spaces must produce valid percent-encoded obsidian:// URI."""
    vault = tmp_path / "My KB"
    vault.mkdir()
    (vault / "Chen 2024.md").write_text(
        "---\ncitekey: chen2024\ntitle: A Study\nauthors:\n  - family: Chen\nyear: 2024\n---\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    entry = passport["literature_corpus"][0]
    assert "My%20KB" in entry["source_pointer"]
    assert "Chen%202024" in entry["source_pointer"]
    assert " " not in entry["source_pointer"]


def test_all_rejected_corpus_produces_empty_passport(tmp_path, load_yaml):
    """All-rejected corpus: passport has empty literature_corpus, rejection_log is populated."""
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "only_invalid.md").write_text(
        "This file has no frontmatter and no parseable structure.\n",
        encoding="utf-8",
    )
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0
    passport = load_yaml(p)
    assert passport["literature_corpus"] == []
    rejection = load_yaml(r)
    assert len(rejection["rejected"]) >= 1
    assert rejection["summary"]["total_rejected"] >= 1


# --- v3.10 venue_type frontmatter declaration (spec §3 PR-B item 13) ---

def _import_obsidian():
    import importlib.util
    spec = importlib.util.spec_from_file_location("obsidian_adapter", ADAPTER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_obsidian_declare_venue_type_valid_frontmatter():
    o = _import_obsidian()
    assert o.declare_venue_type({"venue_type": "journal-article"}) == ("journal-article", "user_declared")
    assert o.declare_venue_type({"venue_type": "dissertation"}) == ("dissertation", "user_declared")


def test_obsidian_declare_venue_type_invalid_or_absent():
    o = _import_obsidian()
    # Invalid enum value → unknown/unknown (never guessed).
    assert o.declare_venue_type({"venue_type": "not-a-real-type"}) == ("unknown", "unknown")
    # Absent → unknown/unknown.
    assert o.declare_venue_type({}) == ("unknown", "unknown")
    assert o.declare_venue_type(None) == ("unknown", "unknown")
    # Explicit unknown → unknown/unknown (provenance unknown, not user_declared).
    assert o.declare_venue_type({"venue_type": "unknown"}) == ("unknown", "unknown")


# --- #1059: a frontmatter DOI must satisfy the corpus entry schema -----------

ENTRY_SCHEMA_PATH = REPO_ROOT / "shared/contracts/passport/literature_corpus_entry.schema.json"
REJECTION_SCHEMA_PATH = REPO_ROOT / "shared/contracts/passport/rejection_log.schema.json"


def _validator_for(schema_path):
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def _note(doi_line):
    return (
        "---\ncitekey: smith2024\ntitle: A title\nauthors: \"Smith, A\"\nyear: 2024\n"
        f"{doi_line}\n---\nBody.\n"
    )


def _run_vault(tmp_path, notes, load_yaml):
    vault = tmp_path / "vault"
    vault.mkdir(exist_ok=True)
    for name, content in notes.items():
        (vault / name).write_text(content, encoding="utf-8")
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(vault), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    return load_yaml(p)["literature_corpus"], load_yaml(r)


@pytest.mark.parametrize("doi_line", [
    "doi: 10.1000/xyz",
    "doi: doi:10.1000/xyz",
    "doi: https://doi.org/10.1000/xyz",
    "doi: \"doi:https://doi.org/10.1000/xyz\"",
    "doi: \"https://dx.doi.org/doi: 10.1000/xyz\"",
])
def test_frontmatter_doi_reaches_the_entry_as_a_bare_doi(tmp_path, load_yaml, doi_line):
    corpus, log = _run_vault(tmp_path, {"a.md": _note(doi_line)}, load_yaml)
    assert log["rejected"] == []
    assert corpus[0]["doi"] == "10.1000/xyz"
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])


@pytest.mark.parametrize("doi_line", [
    "doi: not-a-doi",
    "doi: doi.org/10.1000/xyz",
    "doi: 10.1000/xyz and more",
    "doi: 10.12/xyz",
    "doi: 123",
    "doi: 10.1234",
    "doi: 0",
    "doi: true",
    "doi: false",
    "doi: [10.1000/xyz]",
    "doi: {a: 1}",
    "doi: 2024-01-15",
])
def test_frontmatter_doi_that_is_not_bare_is_rejected(tmp_path, load_yaml, doi_line):
    corpus, log = _run_vault(tmp_path, {"a.md": _note(doi_line)}, load_yaml)
    assert corpus == []
    assert len(log["rejected"]) == 1
    row = log["rejected"][0]
    assert row["source"] == "a.md"
    assert row["reason"] == "invalid_field_format"
    assert "DOI" in row["detail"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


@pytest.mark.parametrize("doi_line", ["doi:", "doi: \"\"", "doi: \"   \"", "doi: \"doi:\"",
                                      "doi: https://doi.org/"])
def test_blank_frontmatter_doi_keeps_the_entry_without_a_doi(tmp_path, load_yaml, doi_line):
    corpus, log = _run_vault(tmp_path, {"a.md": _note(doi_line)}, load_yaml)
    assert log["rejected"] == []
    assert "doi" not in corpus[0]


def test_rejected_frontmatter_doi_does_not_reserve_the_citation_key(tmp_path, load_yaml):
    notes = {"a.md": _note("doi: not-a-doi"), "b.md": _note("doi: 10.1000/xyz")}
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert [row["source"] for row in log["rejected"]] == ["a.md"]
    assert [e["citation_key"] for e in corpus] == ["smith2024"]


def test_convention_b_note_never_writes_a_frontmatter_doi(tmp_path, load_yaml):
    note = "---\ndoi: not-a-doi\n---\n# A title\n\n**Authors**: Smith, A.\n**Year**: 2024\n"
    corpus, log = _run_vault(tmp_path, {"a.md": note}, load_yaml)
    assert log["rejected"] == []
    assert "doi" not in corpus[0]


# --- the schema check before an entry is written, and years before 1900 ------

def _note_with(extra):
    return "---\ncitekey: smith2024\ntitle: A title\nauthors: \"Smith, A\"\nyear: 2024\n" + extra + "\n---\nBody.\n"


@pytest.mark.parametrize("note,field", [
    (_note_with("venue: 123"), "venue"),
    (_note_with("venue: [A journal]"), "venue"),
    (_note_with("tags: not-a-list"), "tags"),
    (_note_with("tags: [1, 2]"), "tags"),
    (_note_with("tags: [\"\"]"), "tags"),
    ("---\ncitekey: s\ntitle: T\nauthors: \"S, A\"\nyear: 1\n---\nBody.\n", "year"),
    ("---\ncitekey: s\ntitle: T\nauthors: \"S, A\"\nyear: 3000\n---\nBody.\n", "year"),
    ("---\ncitekey: s\ntitle: T\nauthors: \"S, A\"\nyear: \"0999\"\n---\nBody.\n", "year"),
    ("---\ncitekey: s\ntitle: T\nauthors:\n  - {family: S, orcid: x}\nyear: 2024\n---\nBody.\n", "authors"),
], ids=["venue-int", "venue-list", "tags-text", "tags-int", "tags-blank",
        "year-1", "year-3000", "year-0999", "authors-extra-key"])
def test_note_that_fails_the_schema_is_rejected_and_the_run_continues(tmp_path, load_yaml, note, field):
    good = "---\ncitekey: jones2023\ntitle: T\nauthors: \"Jones, B\"\nyear: 2023\n---\nBody.\n"
    corpus, log = _run_vault(tmp_path, {"a.md": note, "b.md": good}, load_yaml)
    assert [e["citation_key"] for e in corpus] == ["jones2023"]
    assert len(log["rejected"]) == 1
    row = log["rejected"][0]
    assert row["source"] == "a.md"
    assert row["reason"] == "invalid_field_format"
    assert field in row["detail"]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_note_that_fails_the_schema_does_not_reserve_the_citation_key(tmp_path, load_yaml):
    notes = {"a.md": _note_with("venue: 123"), "b.md": _note_with("venue: A journal")}
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert [row["source"] for row in log["rejected"]] == ["a.md"]
    assert [e["citation_key"] for e in corpus] == ["smith2024"]


def test_valid_venue_and_tags_stay_on_the_entry(tmp_path, load_yaml):
    corpus, log = _run_vault(tmp_path, {"a.md": _note_with("venue: A journal\ntags: [x, y]")}, load_yaml)
    assert log["rejected"] == []
    assert corpus[0]["venue"] == "A journal"
    assert corpus[0]["tags"] == ["x", "y"]


def test_convention_b_accepts_a_year_before_1900(tmp_path, load_yaml):
    note = "# A title\n\n**Authors**: Darwin, C.\n**Year**: 1859\n\nNotes here.\n"
    corpus, log = _run_vault(tmp_path, {"a.md": note}, load_yaml)
    assert log["rejected"] == []
    assert corpus[0]["year"] == 1859
    assert "1859" not in corpus[0]["user_notes"]


def test_convention_b_year_outside_the_schema_range_is_rejected(tmp_path, load_yaml):
    note = "# A title\n\n**Authors**: Darwin, C.\n**Year**: 0999\n\nNotes here.\n"
    corpus, log = _run_vault(tmp_path, {"a.md": note}, load_yaml)
    assert corpus == []
    assert log["rejected"][0]["reason"] == "invalid_field_format"
    assert "year" in log["rejected"][0]["detail"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_citekey_with_accented_letters_keeps_its_note(tmp_path, load_yaml):
    """The citation_key pattern is ASCII only, so Müller2020 becomes ASCII (#1184 item 34)."""
    note = "---\ncitekey: Müller2020\ntitle: T\nauthors:\n  - family: Müller\nyear: 2020\n---\n"
    corpus, log = _run_vault(tmp_path, {"a.md": note}, load_yaml)
    assert log["rejected"] == []
    assert [entry["citation_key"] for entry in corpus] == ["Muller2020-e3e64142"]


def test_convention_b_file_name_with_accented_letters_keeps_its_note(tmp_path, load_yaml):
    """Convention B takes the key from the file name, so it is folded the same way (#1184 item 34)."""
    note = "# A title\n\n**Authors**: Müller, A.\n**Year**: 2020\n\nBody.\n"
    corpus, log = _run_vault(tmp_path, {"Müller2020.md": note}, load_yaml)
    assert log["rejected"] == []
    assert [entry["citation_key"] for entry in corpus] == ["Muller2020-e3e64142"]
    assert corpus[0]["authors"][0]["family"] == "Müller"


# --- #1306, #1318: keys folded to ASCII -------------------------------------

def _citekey_note(citekey, *, title="T", year=2020):
    return f"---\ncitekey: {citekey}\ntitle: {title}\nauthors:\n  - family: Müller\nyear: {year}\n---\n"


def _keys_from(base):
    letters = string.ascii_lowercase
    return [base] + [base + a for a in letters] + [base + a + b for a in letters for b in letters]


@pytest.mark.parametrize("folded_first", [True, False])
def test_folded_citekey_does_not_take_the_key_of_a_note_that_needs_no_folding(tmp_path, load_yaml, folded_first):
    folded, valid = "Müller2020", "Muller2020-e3e64142"
    first, second = (folded, valid) if folded_first else (valid, folded)
    notes = {"a.md": _citekey_note(first, title=f"Key {first}"), "b.md": _citekey_note(second, title=f"Key {second}")}
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert log["rejected"] == []
    assert {e["title"]: e["citation_key"] for e in corpus} == {
        f"Key {valid}": valid,
        f"Key {folded}": f"{valid}a",
    }


@pytest.mark.parametrize("first_key, rejected_note, first_expected, second_expected", [
    ("Smith2020", False, "Smith2020", "Smith2020b"),
    ("Smith2020", True, "Smith2020", "Smith2020b"),
    ("Smith 2020", False, "Smith2020b", "Smith2020"),
], ids=["duplicate", "rejected-note", "cleaned-key"])
def test_duplicate_suffix_skips_supplied_key(
    tmp_path, load_yaml, first_key, rejected_note, first_expected, second_expected,
):
    notes = {
        "a.md": _citekey_note(first_key, title="First paper"),
        "b.md": _citekey_note("Smith2020", title="Second paper"),
        "c.md": _citekey_note("Smith2020a", title="Third paper"),
    }
    if rejected_note:
        notes["d.md"] = _citekey_note("Smith2020b", title="")

    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    if rejected_note:
        assert [(row["source"], row["reason"]) for row in log["rejected"]] == [("d.md", "missing_required_field")]
    else:
        assert log["rejected"] == []
    assert {e["title"]: e["citation_key"] for e in corpus} == {
        "First paper": first_expected,
        "Second paper": second_expected,
        "Third paper": "Smith2020a",
    }


def test_duplicate_suffixes_assign_unfolded_keys_first(tmp_path, load_yaml):
    base = "Muller2020-e3e64142"
    notes = {
        "a.md": _citekey_note("Müller2020", title="Folded"),
        "b.md": _citekey_note(base, title="First ASCII"),
        "c.md": _citekey_note(base, title="Second ASCII"),
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert log["rejected"] == []
    assert {e["title"]: e["citation_key"] for e in corpus} == {
        "Folded": f"{base}b",
        "First ASCII": base,
        "Second ASCII": f"{base}a",
    }


def test_duplicate_suffixes_follow_vault_order_across_bases(tmp_path, load_yaml):
    supplied_keys = ["Aa"] + ["A!"] * 702 + ["Aa"]
    notes = {
        f"n{i:03d}.md": _citekey_note(key, title=f"Paper {i}")
        for i, key in enumerate(supplied_keys)
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert log["rejected"] == []
    expected_keys = ["Aa"] + [key for key in _keys_from("A") if key != "Aa"] + ["Aaaa"]
    assert {e["title"]: e["citation_key"] for e in corpus} == {
        f"Paper {i}": key for i, key in enumerate(expected_keys)
    }


def test_duplicate_suffix_ignores_base_that_only_cleaning_produces(tmp_path, load_yaml):
    # `A a` cleans to `Aa`, but no note supplies `Aa`, so the second `A` keeps `Aa` (#1319).
    notes = {
        "a.md": _citekey_note("A", title="First paper"),
        "b.md": _citekey_note("A", title="Second paper"),
        "c.md": _citekey_note("A a", title="Third paper"),
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert log["rejected"] == []
    assert {e["title"]: e["citation_key"] for e in corpus} == {
        "First paper": "A",
        "Second paper": "Aa",
        "Third paper": "Aaa",
    }


def test_duplicate_suffix_exhaustion_ignores_base_that_only_cleaning_produces(tmp_path, load_yaml):
    supplied_keys = ["A"] * 703 + ["A a"]
    notes = {
        f"n{i:03d}.md": _citekey_note(key, title=f"Paper {i}")
        for i, key in enumerate(supplied_keys)
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    by_title = {e["title"]: e["citation_key"] for e in corpus}
    assert len(by_title) == 704
    assert [by_title[f"Paper {i}"] for i in range(703)] == _keys_from("A")
    assert by_title["Paper 703"] == "Aaaa"
    assert log["rejected"] == []


def test_rejected_note_does_not_reserve_its_folded_citekey(tmp_path, load_yaml):
    notes = {"a.md": _citekey_note("Müller2020", year=2500), "b.md": _citekey_note("Müller2020")}
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [("a.md", "invalid_field_format")]
    assert [e["citation_key"] for e in corpus] == ["Muller2020-e3e64142"]


@pytest.mark.parametrize("cited, added", [("王2020", "李2020"), ("Müller2020", "Muller2020")])
def test_note_keeps_its_folded_citekey_when_a_note_is_added_before_it(tmp_path, load_yaml, cited, added):
    """A draft cites the key from the first import (#1318)."""
    before, _ = _run_vault(tmp_path, {"b.md": _citekey_note(cited, title="Cited")}, load_yaml)
    after, log = _run_vault(tmp_path, {"a.md": _citekey_note(added, title="Added")}, load_yaml)
    assert log["rejected"] == []
    assert len({e["citation_key"] for e in after}) == 2
    assert {e["title"]: e["citation_key"] for e in after}["Cited"] == before[0]["citation_key"]


@pytest.mark.parametrize("make_key, base", [
    (lambda i: "王2020", "ref2020-6950e976"),  # one folded key 704 times
    (lambda i: "smith2024", "smith2024"),  # one valid key 704 times
], ids=["folded", "valid"])
def test_note_past_the_last_free_citekey_is_rejected_and_the_run_finishes(tmp_path, load_yaml, make_key, base):
    notes = {f"n{i:03d}.md": _citekey_note(make_key(i)) for i in range(704)}
    notes["z.md"] = _citekey_note("jones2023")
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert sorted(e["citation_key"] for e in corpus) == sorted(_keys_from(base) + ["jones2023"])
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [("n703.md", "duplicate_citation_key")]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


# --- #1320: impossible unquoted YAML dates/timestamps in frontmatter ---------

@pytest.mark.parametrize(
    "bad_frontmatter_line",
    [
        "year: 2023-02-29",
        "created: 2023-04-31",
        "updated: 2023-13-01",
        "date: 0000-01-01",
        "synced_at: 2024-05-01T25:00:00Z",
        "synced_at: 2024-05-01T12:00:00+25:00",
    ],
    ids=[
        "non_leap_feb_29_in_year",
        "april_31_in_extra_field",
        "month_13",
        "year_zero",
        "hour_25_timestamp",
        "tz_offset_25h",
    ],
)
def test_impossible_unquoted_yaml_date_or_timestamp_is_rejected_and_other_notes_import(
    tmp_path, load_yaml, bad_frontmatter_line
):
    """#1320: PyYAML raises ValueError on an unquoted impossible date/timestamp;
    the offending note goes to the rejection log and valid notes still import."""
    good_note = (
        "---\ncitekey: smith2024\ntitle: Valid Note\nauthors:\n  - family: Smith\nyear: 2024\n---\nBody.\n"
    )
    if bad_frontmatter_line.startswith("year:"):
        bad_note = (
            f"---\ncitekey: bad2023\ntitle: Bad Date\nauthors:\n  - family: Doe\n{bad_frontmatter_line}\n---\n"
        )
    else:
        bad_note = (
            "---\ncitekey: bad2023\ntitle: Bad Date\nauthors:\n  - family: Doe\nyear: 2023\n"
            f"{bad_frontmatter_line}\n---\n"
        )
    corpus, log = _run_vault(tmp_path, {"a.md": good_note, "b.md": bad_note}, load_yaml)
    assert [e["citation_key"] for e in corpus] == ["smith2024"]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    assert len(log["rejected"]) == 1
    rej = log["rejected"][0]
    assert rej["source"] == "b.md"
    assert rej["reason"] == "invalid_field_format"
    assert "YAML frontmatter parse error" in rej["detail"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_convention_b_note_with_impossible_frontmatter_date_is_rejected_not_fallen_through(
    tmp_path, load_yaml
):
    """#1320: a Convention B note whose frontmatter has an unquoted impossible
    date is rejected as malformed frontmatter rather than crashing or falling through."""
    good_note = "# Good Paper\n\n**Authors**: Lee, K.\n**Year**: 2022\n\nSummary.\n"
    bad_conv_b = (
        "---\ncreated: 2023-02-29\n---\n\n# Bad Frontmatter Date\n\n"
        "**Authors**: Jones, M.\n**Year**: 2023\n\nSummary.\n"
    )
    corpus, log = _run_vault(tmp_path, {"good2022.md": good_note, "bad2023.md": bad_conv_b}, load_yaml)
    assert [e["citation_key"] for e in corpus] == ["good2022"]
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [
        ("bad2023.md", "invalid_field_format")
    ]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_leap_year_unquoted_date_and_quoted_non_date_string_still_accepted(tmp_path, load_yaml):
    """Valid unquoted leap-year dates (2024-02-29) and quoted strings ('2023-02-29') remain accepted."""
    leap_note = (
        "---\ncitekey: leap2024\ntitle: Leap Day\nauthors:\n  - family: Chen\n"
        "year: 2024-02-29\ncreated: 2024-02-29\n---\n"
    )
    quoted_note = (
        "---\ncitekey: quoted2023\ntitle: Quoted String\nauthors:\n  - family: Park\n"
        "year: '2023-02-29'\n---\n"
    )
    corpus, log = _run_vault(tmp_path, {"a.md": leap_note, "b.md": quoted_note}, load_yaml)
    assert log["rejected"] == []
    assert {e["citation_key"]: e["year"] for e in corpus} == {
        "leap2024": 2024,
        "quoted2023": 2023,
    }


# --- #1184 items 40-42: malformed YAML tags, escapes, and non-mapping frontmatter ---

@pytest.mark.parametrize(
    "bad_frontmatter_line",
    [
        "created: !!timestamp x",
        "flag: !!bool 0",
        "count: !!int ''",
        "ratio: !!float ''",
        r'source_file: "C:\U87654321.pdf"',
        r'source_file: "C:\U00110000.pdf"',
    ],
    ids=[
        "bad_timestamp_tag",
        "bad_bool_tag",
        "empty_int_tag",
        "empty_float_tag",
        "unicode_escape_overflow",
        "unicode_escape_out_of_range",
    ],
)
def test_malformed_yaml_tag_or_escape_is_rejected_and_other_notes_import(
    tmp_path, load_yaml, bad_frontmatter_line
):
    """#1184 items 40-41: mismatched YAML tags and out-of-range \\U escapes
    reject only the offending note and let the rest of the vault import."""
    good_note = (
        "---\ncitekey: smith2024\ntitle: Valid Note\nauthors:\n  - family: Smith\nyear: 2024\n---\nBody.\n"
    )
    bad_note = (
        "---\ncitekey: bad2024\ntitle: Bad Note\nauthors:\n  - family: Doe\nyear: 2024\n"
        f"{bad_frontmatter_line}\n---\nBody.\n"
    )
    corpus, log = _run_vault(tmp_path, {"a.md": good_note, "b.md": bad_note}, load_yaml)
    assert [e["citation_key"] for e in corpus] == ["smith2024"]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    assert len(log["rejected"]) == 1
    rej = log["rejected"][0]
    assert rej["source"] == "b.md"
    assert rej["reason"] == "invalid_field_format"
    assert "YAML frontmatter parse error" in rej["detail"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


@pytest.mark.parametrize(
    "frontmatter_text, expected_type",
    [
        ("[]", "list"),
        ("[1]", "list"),
        ('""', "str"),
        ("0", "int"),
        ("0.0", "float"),
        ("false", "bool"),
    ],
    ids=[
        "empty_list",
        "non_empty_list",
        "empty_string",
        "zero_int",
        "zero_float",
        "false_bool",
    ],
)
def test_non_mapping_frontmatter_including_falsy_types_is_rejected_as_invalid_field_format(
    tmp_path, load_yaml, frontmatter_text, expected_type
):
    """#1184 item 42: falsy non-mapping YAML values such as [] must not be
    coerced to {} or fall through to Convention B."""
    good_note = (
        "---\ncitekey: smith2024\ntitle: Valid Note\nauthors:\n  - family: Smith\nyear: 2024\n---\nBody.\n"
    )
    bad_bare = f"---\n{frontmatter_text}\n---\nJust plain text.\n"
    bad_conv_b = (
        f"---\n{frontmatter_text}\n---\n\n# Valid Heading\n\n"
        "**Authors**: Jones, M.\n**Year**: 2023\n\nSummary.\n"
    )
    corpus, log = _run_vault(
        tmp_path,
        {"a_good.md": good_note, "b_bare.md": bad_bare, "c_conv_b.md": bad_conv_b},
        load_yaml,
    )
    assert [e["citation_key"] for e in corpus] == ["smith2024"]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [
        ("b_bare.md", "invalid_field_format"),
        ("c_conv_b.md", "invalid_field_format"),
    ]
    for row in log["rejected"]:
        assert f"frontmatter parsed as {expected_type}, expected mapping" in row["detail"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


@pytest.mark.parametrize(
    "frontmatter_text",
    ["", "# comment only", "null", "~", "{}"],
    ids=["empty_line", "comment_only", "yaml_null", "yaml_tilde", "empty_mapping"],
)
def test_null_or_empty_mapping_frontmatter_preserves_convention_b(
    tmp_path, load_yaml, frontmatter_text
):
    """#1184 item 42: empty, comment-only, null, and {} frontmatter still
    resolve to an empty mapping and allow Convention B notes to import."""
    note = (
        f"---\n{frontmatter_text}\n---\n\n# Convention B Paper\n\n"
        "**Authors**: Lee, K.\n**Year**: 2022\n\nSummary.\n"
    )
    corpus, log = _run_vault(tmp_path, {"lee2022.md": note}, load_yaml)
    assert log["rejected"] == []
    assert len(corpus) == 1
    assert corpus[0]["citation_key"] == "lee2022"
    assert corpus[0]["title"] == "Convention B Paper"
    assert corpus[0]["year"] == 2022
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_valid_explicit_yaml_tags_and_quoted_windows_path_still_accepted(tmp_path, load_yaml):
    """Valid explicit YAML tags and single-quoted paths with \\U stay accepted."""
    note = (
        "---\n"
        "citekey: valid2024\n"
        "title: !!str Valid Tagged Note\n"
        "authors:\n"
        "  - family: Chen\n"
        "year: !!int '2024'\n"
        "flag: !!bool true\n"
        "created: !!timestamp 2024-02-29\n"
        r"source_file: 'C:\U87654321.pdf'" + "\n"
        "---\nBody.\n"
    )
    corpus, log = _run_vault(tmp_path, {"a.md": note}, load_yaml)
    assert log["rejected"] == []
    assert [(e["citation_key"], e["title"], e["year"]) for e in corpus] == [
        ("valid2024", "Valid Tagged Note", 2024)
    ]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])


def test_mixed_vault_with_invalid_tag_escape_and_empty_list_finishes_import(tmp_path, load_yaml):
    """#1184 items 40-42: a mixed vault containing all reported frontmatter
    defects imports valid Convention A/B notes and logs every invalid note."""
    notes = {
        "01_good_a.md": (
            "---\ncitekey: smith2024\ntitle: Valid A\nauthors:\n  - family: Smith\nyear: 2024\n---\nBody.\n"
        ),
        "02_bad_timestamp.md": "---\ncreated: !!timestamp x\n---\nBody.\n",
        "03_bad_bool.md": "---\nflag: !!bool 0\n---\nBody.\n",
        "04_bad_int.md": "---\ncount: !!int ''\n---\nBody.\n",
        "05_bad_escape.md": '---\npath: "C:\\U87654321.pdf"\n---\nBody.\n',
        "06_empty_list.md": "---\n[]\n---\nBody.\n",
        "good_b2023.md": (
            "---\nnull\n---\n\n# Valid B\n\n**Authors**: Lee, K.\n**Year**: 2023\n\nSummary.\n"
        ),
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert [e["citation_key"] for e in corpus] == ["good_b2023", "smith2024"]
    for entry in corpus:
        _validator_for(ENTRY_SCHEMA_PATH).validate(entry)
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [
        ("02_bad_timestamp.md", "invalid_field_format"),
        ("03_bad_bool.md", "invalid_field_format"),
        ("04_bad_int.md", "invalid_field_format"),
        ("05_bad_escape.md", "invalid_field_format"),
        ("06_empty_list.md", "invalid_field_format"),
    ]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_frontmatter_closed_at_end_of_file_without_newline_is_imported(tmp_path, load_yaml):
    """#1323: a note that ends right after the closing --- is read as frontmatter."""
    note = (
        "---\n"
        "citekey: good2023\n"
        "title: Good One\n"
        "authors:\n"
        "  - family: Doe\n"
        "    given: Ann\n"
        "year: 2023\n"
        "---"
    )
    corpus, log = _run_vault(tmp_path, {"good-nonl.md": note}, load_yaml)
    assert log["rejected"] == []
    assert [(e["citation_key"], e["title"], e["year"]) for e in corpus] == [
        ("good2023", "Good One", 2023)
    ]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])


def test_malformed_frontmatter_closed_at_end_of_file_without_newline_is_rejected(tmp_path, load_yaml):
    """#1323: invalid YAML in a frontmatter closed at EOF is rejected, not read as Convention B."""
    note = "---\ncitekey: bad2023\nbad: [unclosed\n---"
    corpus, log = _run_vault(tmp_path, {"bad-nonl.md": note}, load_yaml)
    assert corpus == []
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [
        ("bad-nonl.md", "invalid_field_format")
    ]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_convention_b_empty_authors_does_not_consume_next_line(tmp_path, load_yaml):
    """An empty **Authors**: line must not match across a newline into **Year**:."""
    note = "# Study Title\n**Authors**:\n**Year**: 2024\n"
    corpus, log = _run_vault(tmp_path, {"empty-authors.md": note}, load_yaml)
    assert corpus == []
    assert [(row["source"], row["reason"]) for row in log["rejected"]] == [
        ("empty-authors.md", "authors_unparseable")
    ]
    assert log["rejected"][0]["missing_fields"] == ["authors"]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_convention_b_empty_heading_and_year_do_not_consume_next_line(tmp_path, load_yaml):
    """Empty # heading and empty **Year**: lines must not capture text from the following line."""
    notes = {
        "empty-title.md": "#\n**Authors**: Smith, A.\n**Year**: 2024\n",
        "empty-year.md": "# Valid Title\n**Authors**: Smith, A.\n**Year**:\n2024\n",
        "valid-tabs.md": "#\tValid Tab Title\n**Authors**:\tSmith, A.\n**Year**:\t2024\t\n",
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert [(e["citation_key"], e["title"], e["year"]) for e in corpus] == [
        ("valid-tabs", "Valid Tab Title", 2024)
    ]
    _validator_for(ENTRY_SCHEMA_PATH).validate(corpus[0])
    assert [
        (row["source"], row["reason"], row["missing_fields"])
        for row in log["rejected"]
    ] == [
        ("empty-title.md", "missing_required_field", ["title"]),
        ("empty-year.md", "missing_required_field", ["year"]),
    ]
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


def test_convention_b_accepts_unicode_horizontal_whitespace(tmp_path, load_yaml):
    """Same-line Unicode spaces (NBSP, full-width space) must still match all three fields."""
    notes = {
        "nbsp-title.md": "# \u00a0NBSP Title\n**Authors**: Smith, A.\n**Year**: 2024\n",
        "nbsp-authors.md": "# Plain Title\n**Authors**:\u00a0Smith, A.\n**Year**: 2024\n",
        "nbsp-year.md": (
            "---\nsource: archive-2019\n---\n"
            "# Year NBSP Title\n**Authors**: Smith, A.\n**Year**: 2024\u00a0\n"
        ),
        "fullwidth-space.md": (
            "#\u3000Full Width Title\n**Authors**:\u3000Smith, A.\n**Year**:\u30002024\u3000\n"
        ),
    }
    corpus, log = _run_vault(tmp_path, notes, load_yaml)
    assert log["rejected"] == []
    assert [
        (e["citation_key"], e["title"], e["authors"], e["year"])
        for e in corpus
    ] == [
        ("fullwidth-space", "Full Width Title", [{"family": "Smith", "given": "A."}], 2024),
        ("nbsp-authors", "Plain Title", [{"family": "Smith", "given": "A."}], 2024),
        ("nbsp-title", "NBSP Title", [{"family": "Smith", "given": "A."}], 2024),
        ("nbsp-year", "Year NBSP Title", [{"family": "Smith", "given": "A."}], 2024),
    ]
    for entry in corpus:
        _validator_for(ENTRY_SCHEMA_PATH).validate(entry)
    _validator_for(REJECTION_SCHEMA_PATH).validate(log)


@pytest.mark.parametrize("trailing", ["\f", "\v", "\x85", "\u2028", "\u2029"])
def test_convention_b_year_accepts_trailing_line_separator(tmp_path, load_yaml, trailing):
    """A separator other than a newline after the year must not make the source year win."""
    note = (
        "---\nsource: archive-2019\n---\n"
        f"# Study Title\n**Authors**: Smith, A.\n**Year**: 2024{trailing}\n"
    )
    corpus, log = _run_vault(tmp_path, {"trailing.md": note}, load_yaml)
    assert log["rejected"] == []
    assert [e["year"] for e in corpus] == [2024]
    assert "user_notes" not in corpus[0]


# --- #1184 item 87: Convention B line separators must not leak into fields ---

_CONVENTION_B_SEPARATORS = ["\n", "\r\n", "\u2028", "\u2029", "\x85", "\f", "\v", "\x1c"]
_CONVENTION_B_SEPARATOR_IDS = ["lf", "crlf", "u2028", "u2029", "nel", "ff", "vt", "fs"]


def _process_note(tmp_path, content, name="smith2024.md"):
    vault = tmp_path / "vault"
    vault.mkdir(exist_ok=True)
    note_path = vault / name
    note_path.write_bytes(content.encode("utf-8"))
    return _import_obsidian().process_file(note_path, vault, vault.name)


@pytest.mark.parametrize("sep", _CONVENTION_B_SEPARATORS, ids=_CONVENTION_B_SEPARATOR_IDS)
def test_convention_b_title_stops_at_line_separator_and_keeps_user_notes(tmp_path, sep):
    """#1184 item 87: text after a line separator on an H1 stays in user_notes."""
    note = f"# Study Title{sep}Keep this note body.\n**Authors**: Smith, A.\n**Year**: 2024\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["title"] == "Study Title"
    assert entry["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry["year"] == 2024
    assert entry["user_notes"] == "Keep this note body.\n"


@pytest.mark.parametrize("sep", _CONVENTION_B_SEPARATORS, ids=_CONVENTION_B_SEPARATOR_IDS)
def test_convention_b_authors_stop_at_line_separator_and_keep_user_notes(tmp_path, sep):
    """#1184 item 87: text after a line separator on **Authors**: stays in user_notes."""
    note = f"# Study Title\n**Authors**: Smith, A.{sep}Keep this note body.\n**Year**: 2024\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["title"] == "Study Title"
    assert entry["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry["year"] == 2024
    assert entry["user_notes"] == "Keep this note body.\n"


def test_convention_b_u2028_between_metadata_lines_preserves_fields_and_notes(tmp_path):
    """#1184 item 87: metadata lines separated by U+2028 match like ordinary lines."""
    note = (
        "---\nsource: archive-2019\n---\n"
        "# Study Title\u2028**Authors**: Smith, A.\u2028**Year**: 2024\u2028Keep this note body.\n"
    )
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["title"] == "Study Title"
    assert entry["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry["year"] == 2024
    assert entry["user_notes"] == "Keep this note body.\n"


@pytest.mark.parametrize(
    "note, expected_reason, expected_missing",
    [
        ("# \u2028Next line\n**Authors**: Smith, A.\n**Year**: 2024\n", "missing_required_field", ["title"]),
        ("# Study Title\n**Authors**:\u2028**Year**: 2024\n", "authors_unparseable", ["authors"]),
        ("# Study Title\n**Authors**: ;\u2028Note body.\n**Year**: 2024\n", "authors_unparseable", ["authors"]),
        ("# Study Title\n**Authors**: Smith, A.\n**Year**:\u20282024\n", "missing_required_field", ["year"]),
    ],
    ids=["empty_title_u2028", "empty_authors_u2028", "punct_authors_u2028", "empty_year_u2028"],
)
def test_convention_b_u2028_does_not_borrow_metadata_from_next_line(
    tmp_path, note, expected_reason, expected_missing
):
    """#1184 item 87: empty or unparseable metadata lines never consume past U+2028."""
    entry, rejection = _process_note(tmp_path, note)
    assert entry is None
    assert rejection["reason"] == expected_reason
    assert rejection["missing_fields"] == expected_missing


def test_convention_b_same_line_unicode_spacing_crlf_and_convention_a_preserved(tmp_path):
    """Same-line NBSP/full-width spaces, CRLF, and Convention A remain intact."""
    conv_b = (
        "#\u00a0Study\u00a0Title\u3000Part\u2028Body\u00a0note.\r\n"
        "**Authors**:\u3000Smith, A.;\u00a0Lee, B.\u00a0C.\r\n"
        "**Year**:\u00a02024\u3000\r\n"
    )
    entry_b, rejection_b = _process_note(tmp_path, conv_b, name="convb2024.md")
    assert rejection_b is None
    assert entry_b["title"] == "Study\u00a0Title\u3000Part"
    assert entry_b["authors"] == [
        {"family": "Smith", "given": "A."},
        {"family": "Lee", "given": "B.\u00a0C."},
    ]
    assert entry_b["year"] == 2024
    assert entry_b["user_notes"] == "Body\u00a0note.\n"

    conv_a = (
        "---\r\ncitekey: conva2024\r\ntitle: Study Title\r\n"
        "authors:\r\n  - family: Smith\r\n    given: A.\r\nyear: 2024\r\n---\r\n"
        "# Body Heading\u2028Note body.\r\n"
    )
    entry_a, rejection_a = _process_note(tmp_path, conv_a, name="conva2024.md")
    assert rejection_a is None
    assert entry_a["citation_key"] == "conva2024"
    assert entry_a["title"] == "Study Title"
    assert entry_a["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry_a["year"] == 2024
    assert entry_a["user_notes"] == "# Body Heading\u2028Note body.\n"


def _assert_metadata_after_example(tmp_path, example):
    note = f"{example}\n# Real title\n**Authors**: Smith, A.\n**Year**: 2024\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["year"] == 2024
    assert entry["title"] == "Real title"
    assert entry["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry["user_notes"] == example + "\n"


@pytest.mark.parametrize("sep", ["\n", "\u2028", "\x85"])
@pytest.mark.parametrize("marker", ["```", "~~~"])
def test_convention_b_ignores_fenced_metadata_but_keeps_example(tmp_path, sep, marker):
    example = sep.join([marker + "markdown", "# Example", "**Authors**: Doe, J.", "**Year**: 1999", marker])
    _assert_metadata_after_example(tmp_path, example)


def test_convention_b_inline_backticks_do_not_open_a_fence(tmp_path):
    _assert_metadata_after_example(tmp_path, "```code```")


def test_convention_b_resumes_after_longer_indented_closer(tmp_path):
    example = "```md\n# Example\n**Authors**: Doe, J.\n**Year**: 1999\n  ````"
    _assert_metadata_after_example(tmp_path, example)


@pytest.mark.parametrize("marker", ["```", "~~~"])
@pytest.mark.parametrize("space", ["\u00a0", "\u3000"], ids=["nbsp", "ideographic"])
@pytest.mark.parametrize("source", ["", "---\nsource: paper-2017.pdf\n---\n"], ids=["no-source", "fallback"])
def test_convention_b_unicode_space_does_not_close_fence(tmp_path, marker, space, source):
    example = f"{marker}md\n{marker}{space}\n{marker}"
    note = f"{source}# Study\n**Authors**: Smith, A.\n{example}\n**Year**: 2024\n"
    entry, rejection = _process_note(tmp_path, note, name="study.md")
    assert rejection is None
    assert entry["year"] == 2024
    assert entry["user_notes"] == example + "\n"


@pytest.mark.parametrize("marker", ["```", "~~~"])
@pytest.mark.parametrize("ending", ["\u00a0", "\u3000", "  "], ids=["nbsp", "ideographic", "code-spaces"])
@pytest.mark.parametrize("newline", ["", "\n"], ids=["eof", "newline"])
def test_convention_b_preserves_unclosed_fence_tail(tmp_path, marker, ending, newline):
    last_line = "code" if ending == "  " else marker
    example = f"{marker}md\n{last_line}{ending}"
    note = f"# Study\n**Authors**: Smith, A.\n**Year**: 2024\n{example}{newline}"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["year"] == 2024
    assert entry["user_notes"] == example + "\n"


@pytest.mark.parametrize("prefix", ["", "Paragraph.\n\n"])
def test_convention_b_preserves_fence_indentation(tmp_path, prefix):
    example = "  ```md\n  # Example\n  ```"
    note = f"# Study\n**Authors**: Smith, A.\n**Year**: 2024\n{prefix}{example}\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["user_notes"] == prefix + example + "\n"


@pytest.mark.parametrize("sep", _CONVENTION_B_SEPARATORS, ids=_CONVENTION_B_SEPARATOR_IDS)
def test_convention_b_closer_allows_spaces_and_tabs_before_line_break(tmp_path, sep):
    note = f"~~~md\n# Example\n  ~~~~ \t{sep}# Study\n**Authors**: Smith, A.\n**Year**: 2024\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["title"] == "Study"


def test_convention_b_fenced_year_does_not_override_source(tmp_path):
    example = "Example:\n  ````md\n```\n~~~~\n```` text\n**Year**: 1999\n  `````"
    note = f"---\nsource: paper-2017.pdf\n---\n# Study\n**Authors**: Smith, A.\n{example}\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["year"] == 2017
    assert entry["user_notes"] == example + "\n"


def test_convention_b_unclosed_fence_cannot_supply_missing_year(tmp_path):
    note = "# Study\n**Authors**: Smith, A.\n~~~\n**Year**: 1999\n"
    entry, rejection = _process_note(tmp_path, note)
    assert entry is None
    assert rejection["missing_fields"] == ["year"]


def test_utf8_bom_frontmatter_and_convention_b_notes_parse(tmp_path):
    """UTF-8 BOM at the start of an Obsidian note must not break frontmatter or H1 parsing."""
    mod = _import_obsidian()
    conv_a_path = tmp_path / "boma2024.md"
    conv_a_path.write_bytes(
        b"\xef\xbb\xbf"
        b"---\n"
        b"citekey: boma2024\n"
        b"title: BOM Convention A Title\n"
        b"authors: Smith, A.\n"
        b"year: 2024\n"
        b"---\n"
        b"Body text.\n"
    )
    entry_a, rejection_a = mod.process_file(conv_a_path, tmp_path, "vault")
    assert rejection_a is None
    assert entry_a["citation_key"] == "boma2024"
    assert entry_a["title"] == "BOM Convention A Title"
    assert entry_a["year"] == 2024

    conv_b_path = tmp_path / "bomb2024.md"
    conv_b_path.write_bytes(
        b"\xef\xbb\xbf"
        b"# BOM Convention B Title\n"
        b"**Authors**: Smith, A.\n"
        b"**Year**: 2024\n"
    )
    entry_b, rejection_b = mod.process_file(conv_b_path, tmp_path, "vault")
    assert rejection_b is None
    assert entry_b["citation_key"] == "bomb2024"
    assert entry_b["title"] == "BOM Convention B Title"
    assert entry_b["year"] == 2024

    fm, body = mod.split_frontmatter("\ufeff---\ncitekey: direct2024\n---\nHello\n")
    assert fm == {"citekey": "direct2024"}
    assert body == "Hello\n"

    # Zero-BOM Convention B baseline
    zero_bom_text = (
        "Note\n"
        "# Zero BOM Title\n"
        "**Authors**: Smith, A.\n"
        "**Year**: 2024\n"
    )
    zero_path = tmp_path / "zerobom2024.md"
    zero_path.write_text(zero_bom_text, encoding="utf-8")
    fm_zero, body_zero = mod.split_frontmatter(zero_bom_text)
    assert fm_zero is None
    assert body_zero.startswith("Note\n")
    entry_zero, rejection_zero = mod.process_file(zero_path, tmp_path, "vault")
    assert rejection_zero is None
    assert entry_zero["user_notes"] == "Note\n"

    # Double leading U+FEFF: only the single file-level BOM is stripped; the
    # second U+FEFF is part of the text and must be preserved identically by
    # both split_frontmatter() and process_file().
    double_bom_text = (
        "\ufeff\ufeffNote\n"
        "# Double BOM Title\n"
        "**Authors**: Smith, A.\n"
        "**Year**: 2024\n"
    )
    double_path = tmp_path / "doublebom2024.md"
    double_path.write_bytes(double_bom_text.encode("utf-8"))
    fm_double, body_double = mod.split_frontmatter(double_bom_text)
    assert fm_double is None
    assert body_double.startswith("\ufeffNote\n")
    entry_double, rejection_double = mod.process_file(double_path, tmp_path, "vault")
    assert rejection_double is None
    assert entry_double["title"] == "Double BOM Title"
    assert entry_double["authors"] == [{"family": "Smith", "given": "A."}]
    assert entry_double["year"] == 2024
    assert entry_double["user_notes"] == "\ufeffNote\n"


# --- #1184 item 79: year taken from the `source:` field of a Convention B note ---


@pytest.mark.parametrize(
    ("source", "year"),
    [
        ("book-1899.pdf", 1899),
        ("archive/1687_principia.pdf", 1687),
        ("archive-2019", 2019),
        ("scan-20240115.pdf", 2024),
        # A DOI registrant code or an arXiv identifier is not a year.
        ("https://doi.org/10.1901/jeab.1968.11-267", 1968),
        ("https://doi.org/10.1787/eag-2023-en", 2023),
        ("https://doi.org/10.1038/s41586-2021", 2021),
        ("https://arxiv.org/abs/1412.1800 (2014)", 2014),
        # Two numbers with a dot between them are not always an identifier.
        ("minutes-10.2023.pdf", 2023),
        ("report-2019.2020.pdf", 2019),
    ],
)
def test_convention_b_year_from_source(tmp_path, source, year):
    note = f"---\nsource: {source}\n---\n# Study Title\n**Authors**: Smith, A.\n"
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["year"] == year


@pytest.mark.parametrize(
    "source",
    [
        "https://doi.org/10.1542/peds.abc",
        "https://arxiv.org/abs/1706.03762",
        "https://arxiv.org/abs/2001.08361v1",
        "https://arxiv.org/abs/1412.1800",
        "https://arxiv.org/abs/1412.1800v1",
        "2001.01999",
        "https://doi.org/10.48550/arXiv.1412.1800",
        "10.11999/article",
        "https://doi.org/10.1002/sim.1697",
        "https://doi.org/10.1038/s41586-abc",
    ],
)
def test_convention_b_source_identifier_is_not_a_year(tmp_path, source):
    note = f"---\nsource: {source}\n---\n# Study Title\n**Authors**: Smith, A.\n"
    entry, rejection = _process_note(tmp_path, note)
    assert entry is None
    assert "year" in str(rejection)


def test_convention_b_explicit_year_wins_over_the_source_identifier(tmp_path):
    note = ("---\nsource: https://arxiv.org/abs/1412.1800\n---\n"
            "# Study Title\n**Authors**: Smith, A.\n**Year**: 2014\n")
    entry, rejection = _process_note(tmp_path, note)
    assert rejection is None
    assert entry["year"] == 2014
