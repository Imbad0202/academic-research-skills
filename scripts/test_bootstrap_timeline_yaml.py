"""Tests for bootstrap_timeline_yaml.py (opt-in Crossref + pdftotext)."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts/bootstrap_timeline_yaml.py"
AUDIT_SCRIPT = REPO_ROOT / "scripts/temporal_integrity_audit.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _load_script_module():
    return _load_module("bootstrap_timeline_yaml", SCRIPT)


def _fake_requests_for_payload(payload):
    class FakeResponse:
        status_code = 200

        def json(self):
            return payload

    class FakeRequests:
        @staticmethod
        def get(url, timeout):
            return FakeResponse()

    return FakeRequests


def test_bootstrap_dry_run_emits_skeleton(tmp_path):
    """Dry-run produces a timeline.yaml skeleton without calling Crossref/pdftotext."""
    corpus = tmp_path / "corpus.yaml"
    corpus.write_text(yaml.safe_dump({
        "literature_corpus": [
            {"citation_key": "alpha", "title": "Alpha", "authors": [{"family": "Smith"}],
             "year": 2024, "source_pointer": "doi:10.1/alpha", "doi": "10.1/alpha"},
        ]
    }))
    out = tmp_path / "timeline.yaml"
    result = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--corpus", str(corpus),
         "--output", str(out),
         "--dry-run"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, f"stderr={result.stderr}"
    assert out.exists()
    data = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0"
    sources = data["sources"]
    assert len(sources) == 1
    assert sources[0]["citation_key"] == "alpha"
    # Dry run: published_date.method should NOT be crossref_lookup (no API call)
    # Acceptable: either falls back to corpus year (method: adapter_metadata) OR absent
    pd = sources[0].get("published_date")
    if pd is not None:
        assert pd.get("provenance", {}).get("method") != "crossref_lookup"


def test_bootstrap_validates_against_timeline_schema(tmp_path):
    """Generated timeline.yaml must validate against timeline.schema.json."""
    import jsonschema
    corpus = tmp_path / "corpus.yaml"
    corpus.write_text(yaml.safe_dump({
        "literature_corpus": [
            {"citation_key": "alpha", "title": "Alpha", "authors": [{"family": "Smith"}],
             "year": 2024, "source_pointer": "doi:10.1/alpha", "doi": "10.1/alpha"},
        ]
    }))
    out = tmp_path / "timeline.yaml"
    result = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--corpus", str(corpus),
         "--output", str(out),
         "--dry-run"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    data = yaml.safe_load(out.read_text(encoding="utf-8"))
    schema = json.loads((REPO_ROOT / "shared/contracts/passport/timeline.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(data, schema)  # should not raise


def test_crossref_lookup_quotes_doi_path(monkeypatch):
    module = _load_script_module()
    captured = []

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"message": {"title": ["ok"]}}

    class FakeRequests:
        @staticmethod
        def get(url, timeout):
            captured.append((url, timeout))
            return FakeResponse()

    monkeypatch.setattr(module, "requests", FakeRequests)

    result = module._crossref_lookup("10.1000/foo?bar=baz", dry_run=False)

    assert result == {"title": ["ok"]}
    assert captured == [
        ("https://api.crossref.org/works/10.1000%2Ffoo%3Fbar%3Dbaz", 10)
    ]


def test_bootstrap_entry_locator_matches_queried_url(monkeypatch):
    # Codex follow-up to #310: the lookup encodes the DOI, so the recorded
    # source_locator must point at the same encoded URL — not the raw DOI —
    # or provenance references a resource that was never queried.
    module = _load_script_module()

    monkeypatch.setattr(
        module,
        "_crossref_lookup",
        lambda doi, dry_run: {"issued": {"date-parts": [[2024, 3]]}},
    )

    out = module._bootstrap_entry(
        {"citation_key": "foo2024", "doi": "10.1000/foo?bar=baz"},
        dry_run=False,
    )

    assert out["published_date"]["provenance"]["source_locator"] == (
        "https://api.crossref.org/works/10.1000%2Ffoo%3Fbar%3Dbaz"
    )


def test_pdftotext_uses_resolved_executable(monkeypatch, tmp_path):
    module = _load_script_module()
    pdf = tmp_path / "paper.pdf"
    pdf.touch()
    calls = []

    class FakeCompleted:
        returncode = 0
        stdout = "\nFirst line\nSecond line\n"

    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/local/bin/pdftotext")
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda args, **kwargs: calls.append((args, kwargs)) or FakeCompleted(),
    )

    result = module._pdftotext_first_line(pdf, dry_run=False)

    assert result == "First line"
    assert calls[0][0][0] == "/usr/local/bin/pdftotext"


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(None, id="null-root"),
        pytest.param([], id="list-root"),
        pytest.param("maintenance", id="str-root"),
        pytest.param(123, id="int-root"),
        pytest.param({}, id="missing-message"),
        pytest.param({"message": None}, id="null-message"),
        pytest.param({"message": "maintenance"}, id="str-message"),
        pytest.param({"message": ["10.1000/a"]}, id="list-message"),
        pytest.param({"message": 123}, id="int-message"),
    ],
)
def test_crossref_lookup_returns_none_on_malformed_payload(monkeypatch, payload):
    module = _load_script_module()
    monkeypatch.setattr(module, "requests", _fake_requests_for_payload(payload))

    assert module._crossref_lookup("10.1000/a", dry_run=False) is None


def test_bootstrap_entry_falls_back_to_year_when_crossref_record_lacks_date(monkeypatch):
    module = _load_script_module()
    monkeypatch.setattr(
        module,
        "requests",
        _fake_requests_for_payload({"message": {"DOI": "10.1000/a"}}),
    )

    out = module._bootstrap_entry(
        {"citation_key": "a2024", "doi": "10.1000/a", "year": 2024},
        dry_run=False,
    )

    assert out["published_date"] == {
        "value": "2024",
        "precision": "year",
        "open_ended": False,
        "provenance": {
            "method": "adapter_metadata",
            "raw": "2024",
            "source_locator": "literature_corpus[].year",
            "confidence": "medium",
        },
    }


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"message": "maintenance"}, id="str-message"),
        pytest.param({"message": ["10.1000/a"]}, id="list-message"),
        pytest.param(["unexpected"], id="list-root"),
        pytest.param("maintenance", id="str-root"),
        pytest.param({"message": {"issued": None}}, id="issued-none"),
        pytest.param({"message": {"issued": "2024"}}, id="issued-str"),
        pytest.param({"message": {"issued": {"date-parts": None}}}, id="date-parts-none"),
        pytest.param({"message": {"issued": {"date-parts": []}}}, id="date-parts-empty"),
        pytest.param({"message": {"issued": {"date-parts": [[]]}}}, id="date-parts-empty-inner"),
        pytest.param({"message": {"issued": {"date-parts": [[None]]}}}, id="date-parts-null-year"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, None]]}}}, id="date-parts-null-month"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, True]]}}}, id="date-parts-bool-month"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, "bad"]]}}}, id="date-parts-str-month"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, 13]]}}}, id="date-parts-invalid-month"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, 2, 30]]}}}, id="date-parts-invalid-day"),
        pytest.param({"message": {"issued": {"date-parts": [[2024, 3, 15, 1]]}}}, id="date-parts-extra-part"),
        pytest.param({"message": {"issued": {"date-parts": "2024"}}}, id="date-parts-str"),
        pytest.param({"message": {"issued": {"date-parts": ["2024"]}}}, id="date-parts-list-of-str"),
    ],
)
def test_bootstrap_entry_malformed_crossref_payload_degrades_to_year_fallback(
    monkeypatch, payload
):
    module = _load_script_module()
    monkeypatch.setattr(module, "requests", _fake_requests_for_payload(payload))

    out = module._bootstrap_entry(
        {"citation_key": "a2024", "doi": "10.1000/a", "year": 2024},
        dry_run=False,
    )

    assert out["published_date"] == {
        "value": "2024",
        "precision": "year",
        "open_ended": False,
        "provenance": {
            "method": "adapter_metadata",
            "raw": "2024",
            "source_locator": "literature_corpus[].year",
            "confidence": "medium",
        },
    }


def test_bootstrap_entry_non_dict_lookup_return_falls_back_to_year(monkeypatch):
    module = _load_script_module()
    monkeypatch.setattr(module, "_crossref_lookup", lambda doi, dry_run: "maintenance")

    out = module._bootstrap_entry(
        {"citation_key": "a2024", "doi": "10.1000/a", "year": 2024},
        dry_run=False,
    )

    assert out["published_date"]["value"] == "2024"
    assert out["published_date"]["provenance"]["method"] == "adapter_metadata"


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param({"citation_key": "a2024", "doi": "10.1000/a"}, id="missing-year"),
        pytest.param({"citation_key": "a2024", "doi": "10.1000/a", "year": None}, id="none-year"),
    ],
)
def test_bootstrap_entry_omits_published_date_when_crossref_unusable_and_year_missing(
    monkeypatch, entry
):
    module = _load_script_module()
    monkeypatch.setattr(
        module,
        "requests",
        _fake_requests_for_payload({"message": {"DOI": "10.1000/a"}}),
    )

    out = module._bootstrap_entry(entry, dry_run=False)

    assert "published_date" not in out


@pytest.mark.parametrize(
    ("date_parts", "expected_value", "expected_precision"),
    [
        pytest.param([[2024]], "2024", "year", id="year"),
        pytest.param([[2024, 3]], "2024-03", "month", id="month"),
        pytest.param([[2024, 3, 15]], "2024-03-15", "day", id="day"),
    ],
)
def test_bootstrap_entry_valid_crossref_date_parts_preserve_precedence_and_format(
    monkeypatch, date_parts, expected_value, expected_precision
):
    module = _load_script_module()
    monkeypatch.setattr(
        module,
        "requests",
        _fake_requests_for_payload({"message": {"issued": {"date-parts": date_parts}}}),
    )

    out = module._bootstrap_entry(
        {"citation_key": "a2024", "doi": "10.1000/a", "year": 2023},
        dry_run=False,
    )

    assert out["published_date"] == {
        "value": expected_value,
        "precision": expected_precision,
        "open_ended": False,
        "provenance": {
            "method": "crossref_lookup",
            "raw": str(date_parts[0]),
            "source_locator": "https://api.crossref.org/works/10.1000%2Fa",
            "confidence": "high",
        },
    }


def test_bootstrap_entry_without_doi_uses_year_without_crossref_call(monkeypatch):
    module = _load_script_module()
    requested_urls = []

    class RecordingRequests:
        @staticmethod
        def get(*args, **kwargs):
            requested_urls.append(args[0] if args else kwargs.get("url"))
            return None

    monkeypatch.setattr(module, "requests", RecordingRequests)

    out = module._bootstrap_entry({"citation_key": "nodoi2024", "year": 2024}, dry_run=False)

    assert requested_urls == []
    assert out["published_date"]["value"] == "2024"
    assert out["published_date"]["provenance"]["method"] == "adapter_metadata"


def test_bootstrap_main_and_temporal_audit_retain_fallback_dates(monkeypatch, tmp_path):
    """End-to-end offline check: retained fallback dates remain schema-valid and drive P4 causal audit."""
    import jsonschema

    module = _load_script_module()
    audit_mod = _load_module("temporal_integrity_audit", AUDIT_SCRIPT)

    payloads = {
        "https://api.crossref.org/works/10.1000%2Fa": {"message": {"DOI": "10.1000/a"}},
        "https://api.crossref.org/works/10.1000%2Fc": {
            "message": {"issued": {"date-parts": [[2025, None]]}}
        },
        "https://api.crossref.org/works/10.1000%2Fb": {
            "message": {"issued": {"date-parts": [[2020, 6, 1]]}}
        },
    }

    requested_urls = []

    class FakeRequests:
        @staticmethod
        def get(url, timeout=None, **kwargs):
            requested_urls.append(url)

            class FakeResponse:
                status_code = 200 if url in payloads else 404

                def json(self):
                    return payloads[url]

            return FakeResponse()

    monkeypatch.setattr(module, "requests", FakeRequests)

    corpus = tmp_path / "corpus.yaml"
    corpus.write_text(
        yaml.safe_dump(
            {
                "literature_corpus": [
                    {
                        "citation_key": "a2024",
                        "title": "Undated Crossref Work",
                        "authors": [{"family": "Alpha"}],
                        "year": 2024,
                        "source_pointer": "doi:10.1000/a",
                        "doi": "10.1000/a",
                    },
                    {
                        "citation_key": "c2025",
                        "title": "Malformed Crossref Work",
                        "authors": [{"family": "Gamma"}],
                        "year": 2025,
                        "source_pointer": "doi:10.1000/c",
                        "doi": "10.1000/c",
                    },
                    {
                        "citation_key": "b2020",
                        "title": "Dated Crossref Work",
                        "authors": [{"family": "Beta"}],
                        "year": 2020,
                        "source_pointer": "doi:10.1000/b",
                        "doi": "10.1000/b",
                    },
                ]
            }
        )
    )
    out = tmp_path / "timeline.yaml"

    assert module.main(["--corpus", str(corpus), "--output", str(out)]) == 0
    assert sorted(requested_urls) == sorted(payloads)
    timeline = yaml.safe_load(out.read_text(encoding="utf-8"))

    schema = json.loads(
        (REPO_ROOT / "shared/contracts/passport/timeline.schema.json").read_text(encoding="utf-8")
    )
    jsonschema.validate(timeline, schema)

    by_key = {src["citation_key"]: src for src in timeline["sources"]}
    assert by_key["a2024"]["published_date"]["value"] == "2024"
    assert by_key["a2024"]["published_date"]["provenance"]["method"] == "adapter_metadata"
    assert by_key["c2025"]["published_date"]["value"] == "2025"
    assert by_key["c2025"]["published_date"]["provenance"]["method"] == "adapter_metadata"
    assert by_key["b2020"]["published_date"]["value"] == "2020-06-01"
    assert by_key["b2020"]["published_date"]["provenance"]["method"] == "crossref_lookup"

    draft = (
        "The undated report <!--ref:a2024--> caused the baseline <!--ref:b2020-->. "
        "The malformed report <!--ref:c2025--> caused the baseline <!--ref:b2020-->. "
        "The baseline <!--ref:b2020--> preceded the undated report <!--ref:a2024-->.\n"
    )
    audit_result = audit_mod.audit(
        draft=draft,
        timeline=timeline,
        citation_provenance={
            "schema_version": "1.0",
            "audit_run_id": "2026-05-18T12:34:56Z-a1b2",
            "entries": [],
        },
        report_reference_date="2026-05-18",
        audit_run_id="2026-05-18T12:34:56Z-a1b2",
    )
    inversions = [
        finding
        for finding in audit_result["findings"]
        if finding["finding_kind"] == "TEMPORAL-CAUSAL-INVERSION"
    ]
    assert len(inversions) == 2
    assert [f["bound_dates"]["left"]["ref_slug"] for f in inversions] == ["a2024", "c2025"]
    assert [f["bound_dates"]["left"]["value"] for f in inversions] == [
        "2024-01-01",
        "2025-01-01",
    ]
    assert all(
        f["bound_dates"]["right"]["ref_slug"] == "b2020"
        and f["bound_dates"]["right"]["value"] == "2020-06-01"
        for f in inversions
    )


def test_bootstrap_reads_utf8_corpus_on_non_utf8_locale(tmp_path):
    """The corpus passport is UTF-8 whatever the locale is."""
    corpus = tmp_path / "corpus.yaml"
    corpus.write_text(
        yaml.safe_dump(
            {
                "literature_corpus": [
                    {
                        "citation_key": "hong2024",
                        "title": "학습 시간 연구",
                        "authors": [{"family": "홍"}],
                        "year": 2024,
                        "source_pointer": "file:///hong2024.pdf",
                    }
                ]
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    out = tmp_path / "timeline.yaml"
    # ASCII on POSIX, the ANSI code page on Windows.
    env = {**os.environ, "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0", "LC_ALL": "C"}
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--corpus", str(corpus), "--output", str(out), "--dry-run"],
        capture_output=True, env=env,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert [s["citation_key"] for s in yaml.safe_load(out.read_text(encoding="utf-8"))["sources"]] == ["hong2024"]


def test_bootstrap_does_not_garble_the_corpus_with_a_single_byte_default(monkeypatch, tmp_path):
    """Code page 1251 decodes most UTF-8 text without an error, into other characters."""
    module = _load_module("bootstrap_timeline_yaml", SCRIPT)
    for name in ("read_text", "write_text"):
        real = getattr(Path, name)

        def with_default(self, *args, _real=real, **kwargs):
            kwargs.setdefault("encoding", "cp1251")
            return _real(self, *args, **kwargs)

        monkeypatch.setattr(Path, name, with_default)
    venue = "한국교육학회"
    corpus = tmp_path / "corpus.yaml"
    corpus.write_text(
        "literature_corpus:\n"
        f"- {{citation_key: hong2024, title: T, year: 2024, venue: {venue}}}\n",
        encoding="utf-8",
    )
    out = tmp_path / "timeline.yaml"

    assert module.main(["--corpus", str(corpus), "--output", str(out), "--dry-run"]) == 0

    assert yaml.safe_load(out.read_bytes())["sources"][0]["type"] == venue


def test_pdftotext_output_is_read_as_utf8(monkeypatch, tmp_path):
    """pdftotext writes UTF-8; a byte that is not UTF-8 must not lose the line."""
    module = _load_module("bootstrap_timeline_yaml", SCRIPT)
    pdf = tmp_path / "cover.pdf"
    pdf.write_bytes(b"%PDF")
    output = "\n學習 연구 2024 ".encode("utf-8") + b"\xff\n"
    real_run = subprocess.run

    def run(argv, **kwargs):
        kwargs.setdefault("encoding", "ascii")
        return real_run([sys.executable, "-c", f"import sys; sys.stdout.buffer.write({output!r})"], **kwargs)

    monkeypatch.setattr(module.shutil, "which", lambda name: name)
    monkeypatch.setattr(module.subprocess, "run", run)

    assert module._pdftotext_first_line(pdf, dry_run=False) == "學習 연구 2024 \ufffd"
