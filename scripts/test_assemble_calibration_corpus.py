"""Mutation tests for assemble_calibration_corpus.py and fetch_calibration_corpus.py (#653)."""

from __future__ import annotations

import importlib
import io
import json
import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import assemble_calibration_corpus as mod
import _calibration_pdf_text as pdftext
from _calibration_pdf_text import TEXT_NORMALIZATION, normalize_extracted_text

pypdf = pytest.importorskip("pypdf")


def make_pool(tmp_path: Path, name: str, ids: list[str]) -> Path:
    path = tmp_path / f"pool-{name}.json"
    path.write_text(json.dumps([{"id": i, "content": {}} for i in ids]), encoding="utf-8")
    return path


def make_pdf(path: Path, pages: int = 2) -> None:
    writer = pypdf.PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    with path.open("wb") as handle:
        writer.write(handle)


def run_select(tmp_path: Path, **kw) -> dict:
    tmp_path.mkdir(parents=True, exist_ok=True)
    acc = make_pool(tmp_path, "acc", kw.pop("accepted", ["a1", "a2", "a3", "a4"]))
    rej = make_pool(tmp_path, "rej", kw.pop("rejected", ["r1", "r2", "r3", "r4"]))
    out = tmp_path / "selection.json"
    argv = [
        "select", "--accepted-pool", str(acc), "--rejected-pool", str(rej),
        "--seed", kw.pop("seed", "s1"), "--n-accepted", "2", "--n-rejected", "2",
        "--candidate-depth", "4", "--out", str(out),
        "--ids-out-dir", str(tmp_path / "corpus"),
    ]
    if "exclusions" in kw:
        exc = tmp_path / "exclusions.json"
        exc.write_text(json.dumps(kw.pop("exclusions")), encoding="utf-8")
        argv += ["--exclusions", str(exc)]
    assert not kw
    assert mod.main(argv) == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_select_is_deterministic(tmp_path):
    first = run_select(tmp_path / "one")
    second = run_select(tmp_path / "two")
    assert first["selected"] == second["selected"]
    assert first["pools"] == second["pools"]


def test_seed_changes_order(tmp_path):
    base = run_select(tmp_path / "one")
    other = run_select(tmp_path / "two", seed="s2")
    assert base["candidates"] != other["candidates"]


def test_exclusion_promotes_next_candidate(tmp_path):
    base = run_select(tmp_path / "one")
    victim = base["selected"]["accepted"][0]
    excluded = run_select(
        tmp_path / "two",
        exclusions=[{"paper_id": victim, "reason": "contamination_probe_hit", "note": ""}],
    )
    assert victim not in excluded["selected"]["accepted"]
    assert len(excluded["selected"]["accepted"]) == 2
    assert any(e["paper_id"] == victim for e in excluded["exclusions_applied"])


def test_unknown_exclusion_reason_refused(tmp_path):
    with pytest.raises(SystemExit, match="unknown exclusion reason"):
        run_select(tmp_path, exclusions=[{"paper_id": "a1", "reason": "vibes"}])


def test_pool_overlap_refused(tmp_path):
    with pytest.raises(SystemExit, match="both pools"):
        run_select(tmp_path, accepted=["x1", "a2", "a3"], rejected=["x1", "r2", "r3"])


def test_quota_exhaustion_refused(tmp_path):
    with pytest.raises(SystemExit, match="exhausted"):
        run_select(tmp_path, accepted=["a1"])


def test_pool_ids_written_and_hashed(tmp_path):
    result = run_select(tmp_path)
    ids = (tmp_path / "corpus" / "pool_accepted_ids.txt").read_text().split()
    assert sorted(ids) == ids
    assert mod.pool_ids_hash(ids) == result["pools"]["accepted"]["ids_sha256"]


# --- freeze / verify -------------------------------------------------------

def freeze_env(tmp_path: Path) -> dict:
    selection = run_select(tmp_path)
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    meta = {"venue_id": "ICLR.cc/2026/Conference", "papers": []}
    for cls, decision in (("accepted", "Accept (Poster)"), ("rejected", "Reject")):
        for pid in selection["selected"][cls]:
            make_pdf(pdf_dir / f"{pid}.pdf")
            meta["papers"].append(
                {
                    "paper_id": pid,
                    "title": f"Title {pid}",
                    "venue_string": "ICLR 2026 Poster" if cls == "accepted" else "Submitted to ICLR 2026",
                    "decision_note_id": f"dec-{pid}",
                    "decision_raw": decision,
                    "pdf_url": f"https://openreview.net/pdf?id={pid}",
                    "retrieved_at": "2026-08-07T00:00:00Z",
                }
            )
    meta_path = tmp_path / "fetched.json"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    return {
        "tmp": tmp_path,
        "selection_path": tmp_path / "selection.json",
        "meta_path": meta_path,
        "pdf_dir": pdf_dir,
        "out_dir": tmp_path,  # corpus/ already written there by select
    }


def run_freeze(env: dict, page_cap: int = 60) -> None:
    assert (
        mod.main(
            [
                "freeze", "--selection", str(env["selection_path"]),
                "--metadata", str(env["meta_path"]), "--pdf-dir", str(env["pdf_dir"]),
                "--out-dir", str(env["out_dir"]), "--page-cap", str(page_cap),
            ]
        )
        == 0
    )


def test_freeze_and_verify_roundtrip(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    papers = json.loads((tmp_path / "corpus" / "papers.json").read_text())
    labels = json.loads((tmp_path / "manifests" / "gold_labels.json").read_text())
    assert len(papers["papers"]) == 4
    assert {r["label"] for r in labels["labels"]} == {"accept", "reject"}
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 0


def test_papers_json_carries_no_decision_vocabulary(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    payload = json.loads((tmp_path / "corpus" / "papers.json").read_text())
    entries = payload["papers"]
    for paper in entries:
        paper["title"] = ""
    haystack = json.dumps(entries).lower()
    for token in ("poster", "spotlight", "accept", "reject", "decision", "venue"):
        assert token not in haystack


def test_leak_guard_fires_on_decision_vocab(tmp_path):
    hits = mod.leak_scan({"papers": [{"title": "safe", "note": "was a Poster"}]})
    assert "poster" in hits
    # Title text is exempt: a paper legitimately titled with such words.
    assert mod.leak_scan({"papers": [{"title": "Rejection sampling"}]}) == []


def test_freeze_page_cap_promotes_next(tmp_path):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    first = selection["selected"]["accepted"][0]
    spare = selection["candidates"]["accepted"][2]
    # Rebuild the capped paper with too many pages and supply the spare.
    (env["pdf_dir"] / f"{first}.pdf").unlink()
    make_pdf(env["pdf_dir"] / f"{first}.pdf", pages=5)
    make_pdf(env["pdf_dir"] / f"{spare}.pdf")
    meta = json.loads(env["meta_path"].read_text())
    meta["papers"].append(
        {
            "paper_id": spare, "title": f"Title {spare}", "venue_string": "ICLR 2026 Poster",
            "decision_note_id": f"dec-{spare}", "decision_raw": "Accept (Poster)",
            "pdf_url": f"https://openreview.net/pdf?id={spare}",
            "retrieved_at": "2026-08-07T00:00:00Z",
        }
    )
    env["meta_path"].write_text(json.dumps(meta), encoding="utf-8")
    run_freeze(env, page_cap=4)
    papers = json.loads((tmp_path / "corpus" / "papers.json").read_text())
    ids = {p["paper_id"] for p in papers["papers"]}
    assert first not in ids and spare in ids
    exclusions = papers["selection"]["exclusions"]
    assert any(
        e["paper_id"] == first and e["reason"] == "page_count_exceeds_cap" for e in exclusions
    )


def test_freeze_refuses_unexpected_decision(tmp_path):
    env = freeze_env(tmp_path)
    meta = json.loads(env["meta_path"].read_text())
    meta["papers"][0]["decision_raw"] = "Desk Reject"
    env["meta_path"].write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(SystemExit, match="unexpected"):
        run_freeze(env)


def test_verify_detects_pdf_tamper(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    victim = json.loads((tmp_path / "corpus" / "papers.json").read_text())["papers"][0]
    make_pdf(env["pdf_dir"] / f"{victim['paper_id']}.pdf", pages=3)  # swapped document
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_verify_detects_label_mutation(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    labels_path = tmp_path / "manifests" / "gold_labels.json"
    payload = json.loads(labels_path.read_text())
    payload["labels"][0]["label"] = "maybe"
    labels_path.write_text(json.dumps(payload), encoding="utf-8")
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_verify_missing_pdf_is_warning_not_failure(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    victim = json.loads((tmp_path / "corpus" / "papers.json").read_text())["papers"][0]
    (env["pdf_dir"] / f"{victim['paper_id']}.pdf").unlink()
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 0


# --- text normalization (shared with the dispatcher) ------------------------

class _FakePage:
    def __init__(self, text: str) -> None:
        self._text = text

    def extract_text(self) -> str:
        return self._text


class _FakeReader:
    def __init__(self, _path) -> None:
        # a lone high surrogate, as pypdf emits from math/symbol fonts
        self.pages = [_FakePage("alpha \ud835 beta"), _FakePage("")]


def test_lone_surrogate_text_is_hashable_and_deterministic(tmp_path, monkeypatch):
    pdf_path = tmp_path / "s.pdf"
    make_pdf(pdf_path)
    monkeypatch.setattr(pdftext.pypdf, "PdfReader", _FakeReader)
    _, text_sha, pages, _ = mod.pdf_facts(pdf_path)
    expected = hashlib.sha256("alpha \ufffd beta\n".encode("utf-8")).hexdigest()
    assert text_sha == expected
    assert pages == 2
    assert normalize_extracted_text("\ud835\udc00") == "\ufffd\ufffd"
    assert normalize_extracted_text("plain") == "plain"


def test_manifest_records_normalization_rule_and_verify_pins_it(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    papers_path = tmp_path / "corpus" / "papers.json"
    payload = json.loads(papers_path.read_text())
    assert payload["extraction"]["text_normalization"] == TEXT_NORMALIZATION
    payload["extraction"]["text_normalization"] = "NFC"  # rule drift, not a version drift
    papers_path.write_text(json.dumps(payload), encoding="utf-8")
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_malformed_pool_id_refused(tmp_path):
    path = make_pool(tmp_path, "bad", ["okID_1", "../escape"])
    with pytest.raises(SystemExit, match="malformed id"):
        mod.load_pool([path])


def test_verify_detects_label_flip_against_decision(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    labels_path = tmp_path / "manifests" / "gold_labels.json"
    payload = json.loads(labels_path.read_text())
    victim = next(r for r in payload["labels"] if r["label"] == "accept")
    victim["label"] = "reject"  # valid enum, contradicts decision_raw
    labels_path.write_text(json.dumps(payload), encoding="utf-8")
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_verify_detects_synchronized_paper_removal(tmp_path):
    env = freeze_env(tmp_path)
    run_freeze(env)
    papers_path = tmp_path / "corpus" / "papers.json"
    labels_path = tmp_path / "manifests" / "gold_labels.json"
    papers = json.loads(papers_path.read_text())
    labels = json.loads(labels_path.read_text())
    gone = papers["papers"].pop()["paper_id"]
    labels["labels"] = [r for r in labels["labels"] if r["paper_id"] != gone]
    papers_path.write_text(json.dumps(papers), encoding="utf-8")
    labels_path.write_text(json.dumps(labels), encoding="utf-8")
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


# --- layout-tell guard (#828) ---------------------------------------------

CAMERA_READY = (
    "Published as a conference paper at ICLR 2026\n"
    "ARIA: AN AGENT FOR RETRIEVAL\nHanyu Wang1 Ruohan Xie1\n1Peking University\nABSTRACT\n"
)
SUBMISSION = (
    "\n".join(f"{n:03d}" for n in range(54))
    + "\nUnder review as a conference paper at ICLR 2026\n"
    "A TITLE\nAnonymous authors\nPaper under double-blind review\nABSTRACT\n"
)


def test_layout_tells_detect_the_three_openreview_signals():
    tells = mod.layout_tells(CAMERA_READY)
    assert tells == {
        "published_header": True, "under_review_header": False,
        "anonymous_authors": False, "line_numbers": False,
    }
    tells = mod.layout_tells(SUBMISSION)
    assert tells == {
        "published_header": False, "under_review_header": True,
        "anonymous_authors": True, "line_numbers": True,
    }
    # A table with a few three-digit cells is not a numbered manuscript.
    few = "\n".join(["100", "200", "300", "results"])
    assert mod.layout_tells(few)["line_numbers"] is False
    assert mod.layout_tells("")["published_header"] is False


def _first_page_by_class(selection: dict, accepted_text: str, rejected_text: str):
    by_id = {}
    for pid in selection["selected"]["accepted"]:
        by_id[pid] = accepted_text
    for pid in selection["selected"]["rejected"]:
        by_id[pid] = rejected_text
    return lambda pdf_path: by_id[Path(pdf_path).stem]


def test_freeze_refuses_when_layout_separates_the_classes(tmp_path, monkeypatch):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, CAMERA_READY, SUBMISSION))
    with pytest.raises(SystemExit) as excinfo:
        run_freeze(env)
    message = str(excinfo.value)
    assert "layout-tell guard" in message
    for signal in ("published_header", "under_review_header", "anonymous_authors", "line_numbers"):
        assert signal in message
    assert not (tmp_path / "corpus" / "papers.json").exists()
    assert not (tmp_path / "manifests" / "gold_labels.json").exists()


def test_freeze_refuses_partial_layout_imbalance(tmp_path, monkeypatch):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    texts = _first_page_by_class(selection, SUBMISSION, SUBMISSION)
    leaky = selection["selected"]["accepted"][0]

    def first_page(pdf_path):
        return CAMERA_READY if Path(pdf_path).stem == leaky else texts(pdf_path)

    monkeypatch.setattr(mod, "first_page_text", first_page)
    with pytest.raises(SystemExit, match="published_header"):
        run_freeze(env)


def test_freeze_records_uniform_layout_and_verify_recomputes_it(tmp_path, monkeypatch):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, SUBMISSION, SUBMISSION))
    run_freeze(env)
    payload = json.loads((tmp_path / "corpus" / "papers.json").read_text())
    check = payload["layout_tell_check"]
    assert check["result"] == "uniform"
    assert check["signals"] == list(mod.LAYOUT_SIGNALS)
    assert check["per_class"]["accepted"] == check["per_class"]["rejected"]
    assert check["per_class"]["accepted"]["line_numbers"] == 2
    assert "papers" in payload and all("layout" not in p for p in payload["papers"])
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 0

    # The same manifest against PDFs whose layout now separates: verify FAILs.
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, CAMERA_READY, SUBMISSION))
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_verify_partial_cache_cannot_clear_but_can_still_refuse(tmp_path, monkeypatch, capsys):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, SUBMISSION, SUBMISSION))
    run_freeze(env)
    victim = selection["selected"]["accepted"][0]
    (env["pdf_dir"] / f"{victim}.pdf").unlink()
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 0
    assert "layout-tell check partial" in capsys.readouterr().out
    # The remaining PDFs still prove a separation: FAIL, even with one missing.
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, CAMERA_READY, SUBMISSION))
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 1


def test_layout_tells_survive_extractor_line_breaks():
    broken = "Under review as a\nconference paper at ICLR 2027\nAnonymous\nauthors\n" + "\n".join(f"{n:03d}" for n in range(12))
    tells = mod.layout_tells(broken)
    assert tells["under_review_header"] and tells["anonymous_authors"] and tells["line_numbers"]


def test_verify_warns_on_manifest_without_layout_block(tmp_path, monkeypatch, capsys):
    env = freeze_env(tmp_path)
    selection = json.loads(env["selection_path"].read_text())
    monkeypatch.setattr(mod, "first_page_text", _first_page_by_class(selection, SUBMISSION, SUBMISSION))
    run_freeze(env)
    papers_path = tmp_path / "corpus" / "papers.json"
    payload = json.loads(papers_path.read_text())
    del payload["layout_tell_check"]
    papers_path.write_text(json.dumps(payload, indent=2) + "\n")
    assert mod.main(["verify", "--out-dir", str(tmp_path), "--pdf-dir", str(env["pdf_dir"])]) == 0
    assert "predates the layout-tell check" in capsys.readouterr().out


# --- capture (#828): fetch_calibration_corpus.py against a fake client -----

VENUE_2027 = "ICLR.cc/2027/Conference"


class FakeOpenReview:
    """The four client calls the fetch script makes, over made-up papers."""

    def __init__(self, venue_id: str, accepted: list[str], rejected: list[str]) -> None:
        self.accepted = accepted
        self.pools = {venue_id: accepted, f"{venue_id}/Rejected_Submission": rejected}
        self.venue_id = venue_id
        self.pages: dict[str, int] = {}
        self.calls: list[str] = []

    def get_all_notes(self, content):
        self.calls.append(f"pool {content['venueid']}")
        return [self.paper(pid) for pid in self.pools[content["venueid"]]]

    def get_note(self, paper_id):
        self.calls.append(f"note {paper_id}")
        return self.paper(paper_id)

    def paper(self, paper_id):
        venueid = next(v for v, ids in self.pools.items() if paper_id in ids)
        content = {"title": f"Title {paper_id}", "venue": "made up", "venueid": venueid}
        content = {key: {"value": value} for key, value in content.items()}
        return SimpleNamespace(id=paper_id, number=int(paper_id[1:]), content=content)

    def get_notes(self, forum, invitation):
        assert invitation == f"{self.venue_id}/Submission{forum[1:]}/-/Decision"
        self.calls.append(f"decision {forum}")
        decision = "Accept (Poster)" if forum in self.accepted else "Reject"
        return [SimpleNamespace(id=f"dec-{forum}", content={"decision": {"value": decision}})]

    def get_attachment(self, field_name, paper_id):
        self.calls.append(f"{field_name} {paper_id}")
        writer = pypdf.PdfWriter()
        for _ in range(self.pages.get(paper_id, 1)):
            writer.add_blank_page(width=200, height=200)
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()


@pytest.fixture
def fetch(monkeypatch, tmp_path):
    """The fetch module, imported as on a machine without openreview-py."""
    monkeypatch.setitem(sys.modules, "openreview", None)
    monkeypatch.delitem(sys.modules, "fetch_calibration_corpus", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    module = importlib.import_module("fetch_calibration_corpus")
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    return module


def fake_2027(n: int = 20) -> FakeOpenReview:
    return FakeOpenReview(
        VENUE_2027, [f"a{i}" for i in range(n)], [f"r{i}" for i in range(n, 2 * n)]
    )


def test_capture_replaces_an_unusable_pdf_and_records_it(fetch, tmp_path, monkeypatch):
    client = fake_2027()
    accepted, rejected = (
        sorted(client.pools[fetch.pool_venueid(VENUE_2027, cls)], key=lambda pid: mod.order_key("s1", cls, pid))
        for cls in mod.CLASSES
    )
    dropped = accepted[:2]
    camera_ready, too_long = dropped
    monkeypatch.setattr(
        mod, "first_page_text", lambda path: CAMERA_READY if path.stem == camera_ready else SUBMISSION
    )
    monkeypatch.setattr(mod, "PAGE_CAP", 2)
    client.pages = {too_long: 3}
    capture = ["--venue-id", VENUE_2027, "--seed", "s1", "--per-class", "7"]
    assert fetch.main(capture, client=client) == 0

    out = tmp_path / "ars-calibration-corpus" / "ICLR.cc-2027-Conference"
    selection = json.loads((out / "selection.json").read_text())
    assert selection["seed"] == "s1"
    assert [(e["paper_id"], e["reason"]) for e in selection["exclusions_applied"]] == [
        (camera_ready, "not_submission_layout"), (too_long, "page_count_exceeds_cap"),
    ]
    assert "published_header=True" in selection["exclusions_applied"][0]["note"]
    assert not set(dropped) & set(selection["selected"]["accepted"])
    asked = [call.removeprefix("pdf ") for call in client.calls if call.startswith("pdf ")]
    assert asked == accepted[:7 + 2] + rejected[:7]
    assert sorted(asked) == sorted(path.stem for path in (out / "pdfs").iterdir())
    assert asked == [p["paper_id"] for p in json.loads((out / "fetched_metadata.json").read_text())["papers"]]

    # A paper dropped by hand: --per-class 6 uses the spare, the capture command replaces it.
    hit = selection["selected"]["accepted"][0]
    ledger = out / "exclusions.json"
    rows = json.loads(ledger.read_text()) + [{"paper_id": hit, "reason": "contamination_probe_hit"}]
    ledger.write_text(json.dumps(rows))
    before = list(client.calls)
    assert fetch.main([*capture[:-1], "6"], client=client) == 0
    assert client.calls == before
    assert fetch.main(capture, client=client) == 0
    assert len(client.calls) == len(before) + 3  # the note, the decision and the PDF of one paper

    run_freeze(
        {
            "selection_path": out / "selection.json", "meta_path": out / "fetched_metadata.json",
            "pdf_dir": out / "pdfs", "out_dir": out,
        }
    )
    papers = json.loads((out / "corpus" / "papers.json").read_text())
    assert papers["source"]["venue_id"] == VENUE_2027
    assert [e["paper_id"] for e in papers["selection"]["exclusions"]] == [*dropped, hit]
    labels = json.loads((out / "manifests" / "gold_labels.json").read_text())
    assert labels["label_transform"].startswith("ICLR 2027 public decision")
    assert mod.main(["verify", "--out-dir", str(out), "--pdf-dir", str(out / "pdfs")]) == 0

    # The same command again reuses the pools, the ledger and the PDFs.
    before = list(client.calls)
    assert fetch.main(capture, client=client) == 0
    assert client.calls == before


def test_capture_stops_when_too_few_usable_papers_remain(fetch, monkeypatch):
    client = fake_2027(8)
    monkeypatch.setattr(
        mod, "first_page_text", lambda path: CAMERA_READY if path.stem in ("a1", "a2") else SUBMISSION
    )
    with pytest.raises(SystemExit, match="accepted: only 6 of 7"):
        fetch.main(["--venue-id", VENUE_2027, "--seed", "s1", "--per-class", "7"], client=client)


def test_capture_looks_at_the_same_candidates_on_every_run(fetch, monkeypatch):
    client = fake_2027()
    monkeypatch.setattr(fetch, "MAX_CANDIDATES", 10)
    monkeypatch.setattr(
        mod, "first_page_text", lambda path: CAMERA_READY if path.stem in client.accepted else SUBMISSION
    )
    for _ in range(2):
        with pytest.raises(SystemExit, match="accepted: only 0 of 7 usable papers in the first 10 "):
            fetch.main(["--venue-id", VENUE_2027, "--seed", "s1", "--per-class", "7"], client=client)
    assert len([call for call in client.calls if call.startswith("pdf a")]) == 10


def test_capture_stops_on_a_pdf_with_a_later_page_it_cannot_read(fetch, monkeypatch):
    client = fake_2027()
    first = min(client.accepted, key=lambda pid: mod.order_key("s1", "accepted", pid))
    client.pages = {first: 2}

    def extract_text(page, *_args, **_kwargs):
        if page.indirect_reference != page.pdf.pages[0].indirect_reference:
            raise pypdf.errors.PdfReadError("made-up fault")
        return SUBMISSION

    monkeypatch.setattr(pypdf.PageObject, "extract_text", extract_text)
    with pytest.raises(SystemExit, match=f"{first}: pypdf cannot read"):
        fetch.main(["--venue-id", VENUE_2027, "--seed", "s1"], client=client)


@pytest.mark.parametrize("accepted,rejected,asked", [
    ([], ["r1"], [f"pool {VENUE_2027}"]),
    (["a1"], [], [f"pool {VENUE_2027}", f"pool {VENUE_2027}/Rejected_Submission"]),
])
def test_capture_refuses_an_empty_pool_and_asks_again_next_time(
        fetch, tmp_path, accepted, rejected, asked):
    client = FakeOpenReview(VENUE_2027, accepted, rejected)
    capture = ["--venue-id", VENUE_2027, "--seed", "s1", "--out", str(tmp_path / "out")]
    for _ in range(2):
        with pytest.raises(SystemExit, match="no papers"):
            fetch.main(capture, client=client)
    assert client.calls == asked * 2


@pytest.mark.parametrize("call,answer,message", [
    ("get_attachment", b"<html>503</html>", "is not a PDF"),
    ("get_attachment", b"%PDF-1.7\n", "pypdf cannot read"),
    ("get_notes", [], "exactly one Decision note, got 0"),
    ("get_notes", [SimpleNamespace(id=f"dec-{n}", content={"decision": {"value": "Reject"}}) for n in (1, 2)],
     "exactly one Decision note, got 2"),
])
def test_fetch_stops_on_an_answer_it_cannot_use(fetch, tmp_path, monkeypatch, call, answer, message):
    client = fake_2027()
    monkeypatch.setattr(client, call, lambda *_args, **_kwargs: answer)
    with pytest.raises(SystemExit, match=message):
        fetch.main(["--venue-id", VENUE_2027, "--seed", "s1"], client=client)
    assert len(list(tmp_path.rglob("pdfs/*"))) == (answer == b"%PDF-1.7\n")


def test_fetch_refuses_a_paper_id_that_is_not_a_plain_file_name(fetch, tmp_path):
    selection = {"candidates": {"accepted": ["../a1"], "rejected": []}, "exclusions_applied": []}
    (tmp_path / "selection.json").write_text(json.dumps(selection))
    client = fake_2027()
    with pytest.raises(SystemExit, match="malformed paper id"):
        fetch.main(["--selection", str(tmp_path / "selection.json")], client=client)
    assert client.calls == []


def test_reconstruction_fetches_the_first_candidates_and_does_not_screen(fetch, tmp_path, monkeypatch):
    client = FakeOpenReview(
        "ICLR.cc/2026/Conference", ["a1", "a2", "a3", "a4"], ["r1", "r2", "r3", "r4"]
    )
    first = run_select(tmp_path)["candidates"]["accepted"][0]
    # As before the capture was added: a row in the exclusion ledger does not shift the slice.
    selection = run_select(tmp_path, exclusions=[{"paper_id": first, "reason": "no_pdf"}])
    monkeypatch.setattr(mod, "first_page_text", lambda _path: CAMERA_READY)
    out = tmp_path / "out"
    assert fetch.main(
        ["--selection", str(tmp_path / "selection.json"), "--out", str(out),
         "--pdf-dir", str(tmp_path / "pdfs"), "--per-class", "2"],
        client=client,
    ) == 0
    fetched = json.loads((out / "fetched_metadata.json").read_text())
    assert fetched["venue_id"] == "ICLR.cc/2026/Conference"
    assert [p["paper_id"] for p in fetched["papers"]] == (
        selection["candidates"]["accepted"][:2] + selection["candidates"]["rejected"][:2]
    )
    assert not (out / "exclusions.json").exists()


@pytest.mark.parametrize("venue", [VENUE_2027, "ICLR.cc/2026/Conference2"])
def test_reconstruction_refuses_a_selection_from_another_venue(fetch, tmp_path, venue):
    """A selection does not name its venue, and the default is ICLR 2026."""
    client = FakeOpenReview(venue, ["a1", "a2", "a3", "a4"], ["r1", "r2", "r3", "r4"])
    run_select(tmp_path)
    with pytest.raises(SystemExit, match="check --venue-id"):
        fetch.main(
            ["--selection", str(tmp_path / "selection.json"), "--out", str(tmp_path / "out"),
             "--pdf-dir", str(tmp_path / "pdfs"), "--per-class", "2"],
            client=client,
        )


@pytest.mark.parametrize("cut", ["pool_rejected", "fetched_metadata", "exclusions", "a pdf"])
def test_a_cut_off_write_does_not_block_the_next_run(fetch, tmp_path, monkeypatch, cut):
    client = fake_2027()
    early, by_hand = sorted(client.accepted, key=lambda pid: mod.order_key("s1", "accepted", pid))[:2]
    capture = ["--venue-id", VENUE_2027, "--seed", "s1", "--per-class", "7"]
    monkeypatch.setattr(
        mod, "first_page_text", lambda path: CAMERA_READY if path.stem == early else SUBMISSION
    )
    out = tmp_path / "ars-calibration-corpus" / "ICLR.cc-2027-Conference"
    out.mkdir(parents=True)
    (out / "exclusions.json").write_text(
        json.dumps([{"paper_id": by_hand, "reason": "other", "note": "by hand"}])
    )
    write_bytes = Path.write_bytes

    def disk_full(self, data):
        if self.stem != cut and not (cut == "a pdf" and data.startswith(b"%PDF")):
            return write_bytes(self, data)
        write_bytes(self, data[:10])
        raise OSError("No space left on device")

    with monkeypatch.context() as patched:
        patched.setattr(Path, "write_bytes", disk_full)
        with pytest.raises(OSError):
            fetch.main(capture, client=client)
    assert fetch.main(capture, client=client) == 0
    assert len(list((out / "pdfs").glob("*.pdf"))) == 7 + 7 + 1
    assert not [path for path in out.rglob("*.pdf") if path.stat().st_size <= 10]
    excluded = json.loads((out / "exclusions.json").read_text())
    assert [row["paper_id"] for row in excluded] == [by_hand, early]


@pytest.mark.parametrize("page_1,pages,reason", [
    (SUBMISSION, 2, None),
    ("Published as a conference paper at ICLR 2027\n" + SUBMISSION, 2, "not_submission_layout"),
    (SUBMISSION.replace("Under review as a conference paper at ICLR 2026", ""), 2, "not_submission_layout"),
    (SUBMISSION.replace("Anonymous authors", "Hanyu Wang"), 2, "not_submission_layout"),
    (SUBMISSION.partition("053\n")[2], 2, "not_submission_layout"),
    (SUBMISSION, 3, "page_count_exceeds_cap"),
], ids=["usable", "published header", "no review header", "named authors", "no line numbers", "too long"])
def test_each_layout_mark_and_the_page_cap_decide_alone(
        fetch, tmp_path, monkeypatch, page_1, pages, reason):
    monkeypatch.setattr(mod, "first_page_text", lambda _path: page_1)
    monkeypatch.setattr(mod, "PAGE_CAP", 2)
    make_pdf(tmp_path / "a1.pdf", pages)
    problem = fetch.unusable(tmp_path / "a1.pdf")
    assert (problem and problem[0]) == reason


@pytest.mark.parametrize("dry_run_first", [False, True])
@pytest.mark.parametrize("cls,field,value", [
    ("accepted", "venueid", f"{VENUE_2027}/Desk_Rejected_Submission"),
    ("accepted", "decision", "Accept (Something New)"),
    ("rejected", "decision", "Desk Reject"),
])
def test_capture_stops_on_a_paper_that_does_not_fit_its_pool(
        fetch, tmp_path, monkeypatch, cls, field, value, dry_run_first):
    client = fake_2027()
    pool = client.pools[fetch.pool_venueid(VENUE_2027, cls)]
    first = min(pool, key=lambda pid: mod.order_key("s1", cls, pid))
    call = "get_note" if field == "venueid" else "get_notes"
    original = getattr(client, call)

    def changed(*args, **kwargs):
        found = original(*args, **kwargs)
        note = found if field == "venueid" else found[0]
        if first in (note.id, note.id.removeprefix("dec-")):
            note.content[field] = {"value": value}
        return found

    monkeypatch.setattr(mod, "first_page_text", lambda _path: SUBMISSION)
    capture = ["--venue-id", VENUE_2027, "--seed", "s1", "--per-class", "7"]
    if dry_run_first:  # saves a record from before the change
        assert fetch.main([*capture, "--dry-run"], client=client) == 0
    monkeypatch.setattr(client, call, changed)
    for _ in range(2):
        with pytest.raises(SystemExit, match=f"{first} does not fit the {cls} pool"):
            fetch.main(capture, client=client)
    assert f"pdf {first}" not in client.calls
    ledger = tmp_path / "ars-calibration-corpus" / "ICLR.cc-2027-Conference" / "exclusions.json"
    ledger.write_text(json.dumps([{"paper_id": first, "reason": "other", "note": "left the pool"}]))
    assert fetch.main(capture, client=client) == 0
    # Corrected on OpenReview: the stop left no record behind, so the next run takes the paper.
    ledger.unlink()
    monkeypatch.setattr(client, call, original)
    assert fetch.main(capture, client=client) == 0
    assert first in json.loads((ledger.parent / "selection.json").read_text())["selected"][cls]
    # A saved record is checked too.
    metadata = ledger.parent / "fetched_metadata.json"
    saved = json.loads(metadata.read_text())
    next(p for p in saved["papers"] if p["paper_id"] == first)["decision_raw"] = "Withdrawn"
    metadata.write_text(json.dumps(saved))
    with pytest.raises(SystemExit, match=f"{first} does not fit the {cls} pool"):
        fetch.main(capture, client=client)


@pytest.mark.parametrize("extra", [["--only", "a1"], ["--per-class", "5"], ["--per-class", "121"]])
def test_capture_refuses_options_that_cannot_fill_the_sample(fetch, extra):
    client = fake_2027()
    with pytest.raises(SystemExit) as stopped:
        fetch.main(["--venue-id", VENUE_2027, "--seed", "s1", *extra], client=client)
    assert stopped.value.code == 2
    assert client.calls == []


def test_capture_refuses_a_folder_that_holds_another_venue(fetch, tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "first_page_text", lambda _path: SUBMISSION)
    capture = ["--seed", "s1", "--out", str(tmp_path / "out"), "--venue-id"]
    assert fetch.main([*capture, VENUE_2027], client=fake_2027()) == 0
    with pytest.raises(SystemExit, match="use another --out"):
        fetch.main([*capture, "ICLR.cc/2026/Conference"], client=fake_2027())
    # A run that stopped before its first paper leaves only the pools behind.
    (tmp_path / "out" / "fetched_metadata.json").unlink()
    with pytest.raises(SystemExit, match="check --venue-id"):
        fetch.main([*capture, "ICLR.cc/2026/Conference"], client=fake_2027())


@pytest.mark.parametrize("typed", ["repo", "REPO"])
def test_fetch_refuses_a_pdf_folder_inside_the_repo(fetch, tmp_path, monkeypatch, typed):
    assert fetch.REPO_ROOT == Path(mod.__file__).resolve().parent.parent
    (tmp_path / "repo").mkdir()
    if not (tmp_path / typed).exists():
        pytest.skip("this disk tells letter case apart")
    monkeypatch.setattr(fetch, "REPO_ROOT", tmp_path / "repo")
    inside = tmp_path / typed / "evals" / "pdfs"
    with pytest.raises(SystemExit, match="inside the repository"):
        fetch.main(
            ["--venue-id", VENUE_2027, "--seed", "s1", "--out", str(tmp_path / "out"),
             "--pdf-dir", str(inside)],
            client=fake_2027(),
        )
    assert not inside.exists()


@pytest.mark.parametrize("present", [None, "OPENREVIEW_USERNAME", "OPENREVIEW_PASSWORD"])
def test_fetch_needs_both_parts_of_the_login(fetch, monkeypatch, capsys, present):
    monkeypatch.delenv("OPENREVIEW_USERNAME", raising=False)
    monkeypatch.delenv("OPENREVIEW_PASSWORD", raising=False)
    if present:
        monkeypatch.setenv(present, "made-up")
    assert fetch.main(["--venue-id", VENUE_2027, "--seed", "s1"]) == 2
    printed = capsys.readouterr()
    assert "OPENREVIEW_USERNAME" in printed.err
    assert "made-up" not in printed.out + printed.err


def test_fetch_passes_the_login_to_the_client_and_nowhere_else(fetch, tmp_path, monkeypatch, capsys):
    logins = []

    def client(**kwargs):
        logins.append(kwargs)
        return fake_2027()

    api = SimpleNamespace(OpenReviewClient=client)
    monkeypatch.setitem(sys.modules, "openreview", SimpleNamespace(api=api))
    monkeypatch.setenv("OPENREVIEW_USERNAME", "made-up-user")
    monkeypatch.setenv("OPENREVIEW_PASSWORD", "made-up-password")
    monkeypatch.setattr(mod, "first_page_text", lambda _path: SUBMISSION)
    assert fetch.main(["--venue-id", VENUE_2027, "--seed", "s1"]) == 0
    assert logins == [{
        "baseurl": "https://api2.openreview.net",
        "username": "made-up-user", "password": "made-up-password",
    }]
    assert len(list(tmp_path.rglob("*.pdf"))) == 12 + 12  # the default for a capture
    printed = capsys.readouterr()
    written = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert "made-up" not in printed.out + printed.err
    assert b"made-up" not in written
