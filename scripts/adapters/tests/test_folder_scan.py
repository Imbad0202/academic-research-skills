"""Tests for scripts/adapters/folder_scan.py."""
from pathlib import Path
import subprocess

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
ADAPTER = REPO_ROOT / "scripts/adapters/folder_scan.py"
FIXTURE_DIR = REPO_ROOT / "scripts/adapters/examples/folder_scan/input_fixture"
EXPECTED_PASSPORT = REPO_ROOT / "scripts/adapters/examples/folder_scan/expected_passport.yaml"
EXPECTED_REJECTION = REPO_ROOT / "scripts/adapters/examples/folder_scan/expected_rejection_log.yaml"

# folder_scan emits machine-dependent absolute paths in source_pointer and
# input_source; widen clean_timestamps for these tests only. T8/T9 must NOT
# widen — their logical URIs are deterministic and broken pointers should
# fail the golden test.
_FOLDER_SCAN_EXTRA = {"source_pointer", "input_source"}


def _run(*args, cwd=None):
    return subprocess.run(
        ["python", str(ADAPTER)] + list(args),
        capture_output=True,
        text=True,
        cwd=cwd or REPO_ROOT,
    )


def test_adapter_exists():
    assert ADAPTER.exists()


def test_happy_path(tmp_path, load_yaml, clean_timestamps):
    passport_out = tmp_path / "passport.yaml"
    rejection_out = tmp_path / "rejection_log.yaml"
    r = _run(
        "--input", str(FIXTURE_DIR),
        "--passport", str(passport_out),
        "--rejection-log", str(rejection_out),
    )
    assert r.returncode == 0, r.stderr

    got = load_yaml(passport_out)
    expected = load_yaml(EXPECTED_PASSPORT)
    assert clean_timestamps(got, _FOLDER_SCAN_EXTRA) == clean_timestamps(
        expected, _FOLDER_SCAN_EXTRA
    )

    got_rej = load_yaml(rejection_out)
    expected_rej = load_yaml(EXPECTED_REJECTION)
    assert clean_timestamps(got_rej, _FOLDER_SCAN_EXTRA) == clean_timestamps(
        expected_rej, _FOLDER_SCAN_EXTRA
    )


def test_empty_folder_emits_empty_passport(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    passport_out = tmp_path / "p.yaml"
    rej_out = tmp_path / "r.yaml"
    r = _run(
        "--input", str(empty),
        "--passport", str(passport_out),
        "--rejection-log", str(rej_out),
    )
    assert r.returncode == 0
    import yaml
    with passport_out.open() as f:
        doc = yaml.safe_load(f)
    assert doc == {"literature_corpus": []}


def test_missing_input_dir_fails_loud(tmp_path):
    r = _run(
        "--input", str(tmp_path / "does-not-exist"),
        "--passport", str(tmp_path / "p.yaml"),
        "--rejection-log", str(tmp_path / "r.yaml"),
    )
    assert r.returncode == 1
    assert "not found" in r.stderr.lower() or "exist" in r.stderr.lower()


def test_deterministic_output(tmp_path, load_yaml, clean_timestamps):
    p1 = tmp_path / "p1.yaml"
    r1_log = tmp_path / "r1.yaml"
    p2 = tmp_path / "p2.yaml"
    r2_log = tmp_path / "r2.yaml"
    _run("--input", str(FIXTURE_DIR), "--passport", str(p1), "--rejection-log", str(r1_log))
    _run("--input", str(FIXTURE_DIR), "--passport", str(p2), "--rejection-log", str(r2_log))
    assert clean_timestamps(load_yaml(p1), _FOLDER_SCAN_EXTRA) == clean_timestamps(
        load_yaml(p2), _FOLDER_SCAN_EXTRA
    )
    assert clean_timestamps(load_yaml(r1_log), _FOLDER_SCAN_EXTRA) == clean_timestamps(
        load_yaml(r2_log), _FOLDER_SCAN_EXTRA
    )


def test_duplicate_collision_handled(tmp_path, load_yaml):
    # #1184 item 82: distinct filenames with the same normalized family, year,
    # and first title word produce the same base citation_key and must be
    # accepted with a disambiguating suffix on the collision.
    dup_dir = tmp_path / "dup"
    dup_dir.mkdir()
    (dup_dir / "Smith2024_study_alpha.pdf").touch()
    (dup_dir / "Smith2024_study_beta.pdf").touch()
    passport_out = tmp_path / "p.yaml"
    rej_out = tmp_path / "r.yaml"
    r = _run(
        "--input", str(dup_dir),
        "--passport", str(passport_out),
        "--rejection-log", str(rej_out),
    )
    assert r.returncode == 0, r.stderr
    entries = load_yaml(passport_out)["literature_corpus"]
    assert len(entries) == 2
    assert [e["citation_key"] for e in entries] == [
        "smith2024study",
        "smith2024studya",
    ]
    assert load_yaml(rej_out)["rejected"] == []


def test_filename_with_spaces_produces_valid_uri(tmp_path, load_yaml):
    # Codex P1 (#1184 item 83): spaces and reserved chars in filenames must be
    # percent-encoded in source_pointer so it is a valid RFC 8089 file:// URI.
    d = tmp_path / "sp"
    d.mkdir()
    pdf = d / "Lee 2024 paper with spaces.pdf"
    pdf.touch()
    p_out = tmp_path / "p.yaml"
    r_out = tmp_path / "r.yaml"
    r = _run("--input", str(d), "--passport", str(p_out), "--rejection-log", str(r_out))
    assert r.returncode == 0, r.stderr
    entries = load_yaml(p_out)["literature_corpus"]
    assert len(entries) == 1
    assert load_yaml(r_out)["rejected"] == []
    ptr = entries[0]["source_pointer"]
    assert ptr == pdf.resolve().as_uri()
    assert " " not in ptr  # raw spaces would be illegal in a URI
    assert "%20" in ptr


def test_chen2024_no_tail_uses_empty_title_hint(tmp_path):
    # Codex P3: empty title_hint exercises make_citation_key fallback path.
    d = tmp_path / "notail"
    d.mkdir()
    (d / "Chen2024.pdf").touch()
    p_out = tmp_path / "p.yaml"
    r_out = tmp_path / "r.yaml"
    r = _run("--input", str(d), "--passport", str(p_out), "--rejection-log", str(r_out))
    assert r.returncode == 0, r.stderr
    import yaml
    with p_out.open() as f:
        doc = yaml.safe_load(f)
    assert len(doc["literature_corpus"]) == 1
    e = doc["literature_corpus"][0]
    assert e["citation_key"] == "chen2024"
    # citation_key must satisfy schema's leading-letter constraint
    assert e["citation_key"][0].isalpha()


def test_mixed_valid_invalid_in_nested_tree(tmp_path):
    # Codex P3: mixed valid+invalid across subdirs. Also covers Codex P2b:
    # rejected entries with the same basename in different subdirs must be
    # distinguishable via a relative-path `source` field.
    root = tmp_path / "root"
    (root / "sub1").mkdir(parents=True)
    (root / "sub2").mkdir(parents=True)
    (root / "Park2022_main.pdf").touch()
    (root / "sub1" / "Lee2021_review.pdf").touch()
    (root / "sub1" / "draft.pdf").touch()
    (root / "sub2" / "draft.pdf").touch()  # same basename, different subdir
    p_out = tmp_path / "p.yaml"
    r_out = tmp_path / "r.yaml"
    r = _run("--input", str(root), "--passport", str(p_out), "--rejection-log", str(r_out))
    assert r.returncode == 0, r.stderr
    import yaml
    with p_out.open() as f:
        passport = yaml.safe_load(f)
    with r_out.open() as f:
        rej = yaml.safe_load(f)
    keys = {e["citation_key"] for e in passport["literature_corpus"]}
    assert keys == {"park2022main", "lee2021review"}
    # Two rejected drafts should each be uniquely identifiable by their source.
    rejected_sources = sorted(r["source"] for r in rej["rejected"])
    assert len(rejected_sources) == 2
    assert len(set(rejected_sources)) == 2, (
        f"basename collisions lost: {rejected_sources}"
    )


def test_symlink_pointing_outside_input_does_not_crash(tmp_path):
    # Symlinks escaping the scanned root can disclose files the user did not
    # intend to include, so they are rejected instead of followed.
    import os
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "Smith2024_real.pdf").touch()
    inside = tmp_path / "inside"
    inside.mkdir()
    os.symlink(outside / "Smith2024_real.pdf", inside / "Smith2024_link.pdf")
    p_out = tmp_path / "p.yaml"
    r_out = tmp_path / "r.yaml"
    r = _run("--input", str(inside), "--passport", str(p_out), "--rejection-log", str(r_out))
    assert r.returncode == 0, r.stderr
    import json
    import yaml
    import jsonschema
    with p_out.open() as f:
        passport = yaml.safe_load(f)
    with r_out.open() as f:
        rejection = yaml.safe_load(f)
    assert passport == {"literature_corpus": []}
    assert rejection["rejected"] == [{
        "detail": "symlink resolves outside the input root",
        "missing_fields": [],
        "raw": "Smith2024_link.pdf",
        "reason": "other",
        "source": "Smith2024_link.pdf",
    }]
    # The emitted rejection log must satisfy the rejection-log contract, not
    # just be crash-free — a non-enum reason would pass the run but break the
    # schema (Codex follow-up to #310).
    schema = json.loads(
        (REPO_ROOT / "shared/contracts/passport/rejection_log.schema.json").read_text()
    )
    jsonschema.validate(rejection, schema)


def test_parseable_non_pdf_extension(tmp_path):
    # Codex P3: filename parser is extension-agnostic — non-PDF parseable
    # files should still be accepted (e.g. .epub, .djvu, .ps).
    d = tmp_path / "ext"
    d.mkdir()
    (d / "Kim2020_book.epub").touch()
    p_out = tmp_path / "p.yaml"
    r_out = tmp_path / "r.yaml"
    r = _run("--input", str(d), "--passport", str(p_out), "--rejection-log", str(r_out))
    assert r.returncode == 0, r.stderr
    import yaml
    with p_out.open() as f:
        doc = yaml.safe_load(f)
    assert len(doc["literature_corpus"]) == 1
    assert doc["literature_corpus"][0]["citation_key"] == "kim2020book"


# --- v3.10 venue_type always unknown/unknown (spec §3 PR-B item 13) ---

def test_folder_scan_venue_type_always_unknown(tmp_path, load_yaml):
    """A filename scan carries no structured type → every entry is unknown/unknown,
    never inferred from the filename (R-L3-2-D)."""
    passport_out = tmp_path / "passport.yaml"
    rejection_out = tmp_path / "rejection_log.yaml"
    r = _run(
        "--input", str(FIXTURE_DIR),
        "--passport", str(passport_out),
        "--rejection-log", str(rejection_out),
    )
    assert r.returncode == 0, r.stderr
    got = load_yaml(passport_out)
    entries = got["literature_corpus"]
    assert entries, "fixture should produce at least one accepted entry"
    for e in entries:
        assert e["venue_type"] == "unknown"
        assert e["venue_type_provenance"] == "unknown"


@pytest.mark.parametrize("name", ["IMG_1234.pdf", "Scan_1500_notes.pdf", "Page1200.pdf"])
def test_number_before_1900_in_a_filename_is_not_read_as_a_year(tmp_path, load_yaml, name):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / name).write_text("x", encoding="utf-8")
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(folder), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    assert load_yaml(p)["literature_corpus"] == []
    assert [row["source"] for row in load_yaml(r)["rejected"]] == [name]


def test_first_of_several_underscored_names_is_the_author(tmp_path, load_yaml):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    for name in ("Anderson_Chen_2024.pdf", "Smith_et_al_2020_feedback.pdf"):
        (folder / name).touch()
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(folder), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    entries = load_yaml(p)["literature_corpus"]
    assert [(e["authors"], e["year"]) for e in entries] == [
        ([{"family": "Anderson"}], 2024),
        ([{"family": "Smith"}], 2020),
    ]


@pytest.mark.parametrize(
    "name, family",
    [
        ("J Smith 2020.pdf", "Smith"),
        ("The2023.pdf", "The"),
        ("The_2023_review.pdf", "The"),
        ("Theodor Smith 2023.pdf", "Theodor"),
    ],
)
def test_the_check_leaves_other_names_alone(tmp_path, load_yaml, name, family):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / name).touch()
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(folder), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    assert [e["authors"] for e in load_yaml(p)["literature_corpus"]] == [[{"family": family}]]


@pytest.mark.parametrize(
    "name",
    [
        "The_Impact_of_AI_2023.pdf",
        "The Impact of AI 2023.pdf",
        "The impact - Smith 2023.pdf",
        "The 2023 review.pdf",
        "The_Jane_2024.pdf",
    ],
)
def test_fallback_rejects_a_filename_that_starts_with_the(tmp_path, load_yaml, name):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / name).touch()
    p = tmp_path / "p.yaml"
    r = tmp_path / "r.yaml"
    res = _run("--input", str(folder), "--passport", str(p), "--rejection-log", str(r))
    assert res.returncode == 0, res.stderr
    assert load_yaml(p)["literature_corpus"] == []
    rows = load_yaml(r)["rejected"]
    assert [(row["source"], row["reason"]) for row in rows] == [(name, "authors_unparseable")]
