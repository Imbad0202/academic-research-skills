"""Authenticated OpenReview fetch for the #653 reviewer-calibration corpus.

Operator tool (network, needs an OpenReview account and `openreview-py`; no CI
path). Reads OPENREVIEW_USERNAME / OPENREVIEW_PASSWORD from the environment
(never from argv), fetches per-paper metadata + the public Decision note + the
PDF for the candidate ids of a selection, and writes:

  <out>/fetched_metadata.json   (freeze input for assemble_calibration_corpus.py)
  <pdf_dir>/<paper_id>.pdf       (local cache; never committed — manuscript
                                  licenses vary, the manifest ships hashes only)

<out> defaults to ~/ars-calibration-corpus/<venue> and <pdf_dir> to <out>/pdfs;
a <pdf_dir> inside the repository is refused.

Capture a new venue (#828):
  python3 scripts/fetch_calibration_corpus.py \
      --venue-id ICLR.cc/2027/Conference --seed SEED [--per-class N]

--per-class N defaults to 12: the 6 selected plus 6 spares.
Lists the accepted and rejected pools, runs `assemble_calibration_corpus.py
select` on them, and downloads candidates in that order until each class has N
PDFs within the page cap whose page 1 still shows the anonymous submission
layout. Any other PDF, such as an early camera-ready one, goes to
<out>/exclusions.json and the next candidate takes its place. The same command
again continues where it stopped and honours rows added to exclusions.json by
hand. It looks at the first 120 candidates per class at most: a run that starts
after the camera-ready replacement stops there instead of downloading a whole
pool.

Reconstruct the committed ICLR 2026 manifest:
  python3 scripts/fetch_calibration_corpus.py \
      --selection evals/heldout/reviewer_calibration/runs/raw/selection.json \
      --out <dir> --pdf-dir <dir> [--per-class N] [--only ID ...] [--dry-run]

--per-class N fetches the first N candidates of each class (default 8: the 6
selected plus 2 spares so a page-cap exclusion at freeze can promote the next
candidate without a second fetch round). Third-party reconstruction: run this,
then `assemble_calibration_corpus.py verify` against the committed manifest.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import assemble_calibration_corpus as corpus

VENUE_ID = "ICLR.cc/2026/Conference"  # the committed manifest's venue
REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_CANDIDATES = 120  # per class, whatever --per-class is: a rerun must not walk further


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def val(content: dict, key: str, default=None):
    v = content.get(key)
    if isinstance(v, dict) and "value" in v:
        return v["value"]
    return v if v is not None else default


def write_whole(path: Path, data: bytes) -> None:
    part = path.with_suffix(".part")  # a cut-off write must not pass for the file
    part.write_bytes(data)
    part.replace(path)


def write_json(path: Path, value) -> None:
    write_whole(path, (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def fetch_one(client, venue_id: str, paper_id: str) -> dict:
    note = client.get_note(paper_id)
    c = note.content
    title = val(c, "title")
    venue_string = val(c, "venue")
    venueid = val(c, "venueid")
    if venueid and not f"{venueid}/".startswith(f"{venue_id}/"):
        raise SystemExit(f"{paper_id} is under {venueid}, not {venue_id}: check --venue-id")
    number = note.number
    # Decision note: a reply on the forum under the Submission<N>/-/Decision invitation.
    dec_inv = f"{venue_id}/Submission{number}/-/Decision"
    decisions = client.get_notes(forum=paper_id, invitation=dec_inv)
    if not decisions:
        # fallback: scan all replies for a `decision` field
        replies = client.get_notes(forum=paper_id)
        decisions = [r for r in replies if "decision" in (r.content or {})]
    if len(decisions) != 1:
        raise SystemExit(f"{paper_id}: expected exactly one Decision note, got {len(decisions)}")
    dec = decisions[0]
    decision_raw = val(dec.content, "decision")
    if not isinstance(decision_raw, str) or not decision_raw:
        raise SystemExit(f"{paper_id}: Decision note {dec.id} has no decision string")

    return {
        "paper_id": paper_id,
        "number": number,
        "title": title,
        "venue_string": venue_string,
        "venueid": venueid,
        "decision_note_id": dec.id,
        "decision_raw": decision_raw,
        "pdf_url": f"https://openreview.net/pdf?id={paper_id}",
        "retrieved_at": utcnow(),
    }


def fetch_pdf(client, paper_id: str, pdf_path: Path) -> None:
    data = client.get_attachment("pdf", paper_id)
    if not data or data[:4] != b"%PDF":
        raise SystemExit(f"{paper_id}: attachment is not a PDF ({len(data or b'')} bytes)")
    write_whole(pdf_path, data)


def pool_venueid(venue_id: str, cls: str) -> str:
    # Once decisions are posted, a submission's venueid is the venue itself
    # (accepted) or its Rejected_Submission partition.
    return venue_id if cls == "accepted" else f"{venue_id}/Rejected_Submission"


def fetch_pools(client, venue_id: str, paths: dict[str, Path]) -> None:
    for cls, path in paths.items():
        venueid = pool_venueid(venue_id, cls)
        notes = client.get_all_notes(content={"venueid": venueid})
        if not notes:
            raise SystemExit(f"no papers under venueid {venueid}: decisions not posted there yet?")
        write_json(path, [{"id": n.id, "number": n.number, "venue": val(n.content, "venue")} for n in notes])


def fits_pool(rec: dict, venue_id: str, cls: str) -> bool:
    """Checked before `freeze`, which may run too late to fetch another paper.
    `freeze` would also take a "Desk Reject"; a pool must not."""
    decision = rec["decision_raw"]
    plain = corpus.ACCEPT_DECISION_RE.match(decision) if cls == "accepted" else decision == "Reject"
    return bool(plain) and rec["venueid"] == pool_venueid(venue_id, cls)


def unusable(pdf_path: Path) -> tuple[str, str] | None:
    """(exclusion reason, note) for a PDF that cannot be in the corpus, else None."""
    tells = corpus.layout_tells(corpus.first_page_text(pdf_path))
    if tells != corpus.SUBMISSION_LAYOUT:
        return "not_submission_layout", "page 1: " + ", ".join(f"{sig}={hit}" for sig, hit in tells.items())
    pages = corpus.pdf_facts(pdf_path)[2]  # reads the text of every page, as `freeze` will
    if pages > corpus.PAGE_CAP:
        return "page_count_exceeds_cap", f"{pages} pages > cap {corpus.PAGE_CAP}"
    return None


def select(out_dir: Path, pools: dict[str, Path], seed: str) -> dict:
    out_path = out_dir / "selection.json"
    ledger = out_dir / "exclusions.json"
    corpus.main(
        [
            "select", "--accepted-pool", str(pools["accepted"]),
            "--rejected-pool", str(pools["rejected"]), "--seed", seed,
            "--candidate-depth", str(MAX_CANDIDATES), "--ids-out-dir", str(out_dir / "corpus"),
            "--out", str(out_path),
            *(["--exclusions", str(ledger)] if ledger.is_file() else []),
        ]
    )
    return json.loads(out_path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None, client=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selection", help="reconstruct this selection instead of capturing a new one")
    ap.add_argument("--venue-id", help=f"required for a capture; with --selection: {VENUE_ID}")
    ap.add_argument("--seed", help="selection seed, required for a capture")
    ap.add_argument("--out")
    ap.add_argument("--pdf-dir")
    ap.add_argument("--per-class", type=int, help="default: 12 for a capture, 8 with --selection")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--dry-run", action="store_true", help="metadata only, no PDF download")
    args = ap.parse_args(argv)
    capture = args.selection is None
    if args.per_class is None:
        args.per_class = 12 if capture else 8
    if capture:
        if not (args.venue_id and args.seed):
            ap.error("give --venue-id and --seed to capture a venue, or --selection to reconstruct one")
        if args.only is not None:
            ap.error("--only needs --selection")
        if not corpus.SAMPLE_PER_CLASS <= args.per_class <= MAX_CANDIDATES:
            ap.error(
                f"--per-class must be from {corpus.SAMPLE_PER_CLASS} (the sample size of each class) "
                f"to {MAX_CANDIDATES} (the candidates a run looks at)"
            )
    venue_id = args.venue_id or VENUE_ID

    out_dir = Path(args.out or Path.home() / "ars-calibration-corpus" / venue_id.replace("/", "-"))
    pdf_dir = Path(args.pdf_dir or out_dir / "pdfs")
    # Compared as folders, not as text: macOS keeps the letter case that was typed.
    folder = pdf_dir.resolve()
    if any(path.exists() and path.samefile(REPO_ROOT) for path in (folder, *folder.parents)):
        raise SystemExit(f"--pdf-dir is inside the repository: {pdf_dir}")

    if client is None:
        user = os.environ.get("OPENREVIEW_USERNAME")
        pw = os.environ.get("OPENREVIEW_PASSWORD")
        if not user or not pw:
            print("OPENREVIEW_USERNAME / OPENREVIEW_PASSWORD not in environment", file=sys.stderr)
            return 2
        import openreview

        client = openreview.api.OpenReviewClient(
            baseurl="https://api2.openreview.net", username=user, password=pw
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "fetched_metadata.json"
    papers: dict[str, dict] = {}
    if out_path.is_file():
        fetched = json.loads(out_path.read_text(encoding="utf-8"))
        if fetched["venue_id"] != venue_id:
            raise SystemExit(f"{out_path} is for {fetched['venue_id']}, not {venue_id}: use another --out")
        papers = {p["paper_id"]: p for p in fetched["papers"]}
    ledger = out_dir / "exclusions.json"
    if capture:
        pools = {cls: out_dir / f"pool_{cls}.json" for cls in corpus.CLASSES}
        if not all(path.is_file() for path in pools.values()):
            fetch_pools(client, venue_id, pools)
        sel = select(out_dir, pools, args.seed)
        excluded = {row["paper_id"] for row in sel["exclusions_applied"]}
        queue = {
            cls: [pid for pid in sel["candidates"][cls][:MAX_CANDIDATES] if pid not in excluded]
            for cls in corpus.CLASSES
        }
    else:
        sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
        queue = {cls: sel["candidates"][cls][: args.per_class] for cls in corpus.CLASSES}
    for pid in [pid for ids in queue.values() for pid in ids]:
        if not corpus.PAPER_ID_RE.match(pid):  # ids become file names below
            raise SystemExit(f"malformed paper id in selection: {pid!r}")

    held = dict.fromkeys(corpus.CLASSES, 0)
    for cls, ids in queue.items():
        for pid in ids:
            if capture and held[cls] == args.per_class:
                break
            if args.only and pid not in args.only:
                continue
            held[cls] += 1
            pdf_path = pdf_dir / f"{pid}.pdf"
            cached = pid in papers and (args.dry_run or pdf_path.is_file())
            rec = papers[pid] if cached else fetch_one(client, venue_id, pid)
            # Before the PDF and the record are saved, so that the next run asks again.
            if capture and not fits_pool(rec, venue_id, cls):
                raise SystemExit(
                    f"{pid} does not fit the {cls} pool: venueid {rec['venueid']!r}, "
                    f"decision {rec['decision_raw']!r}. To leave it out, add it to {ledger}"
                )
            if cached:
                print(f"skip {cls} {pid} (cached)")
            else:
                if not args.dry_run and not pdf_path.is_file():
                    fetch_pdf(client, pid, pdf_path)
                papers[pid] = rec
                size = pdf_path.stat().st_size if pdf_path.is_file() else None
                print(f"ok   {cls} {pid} n={rec['number']} decision={rec['decision_raw']!r} pdf_bytes={size}")
                write_json(out_path, {"venue_id": venue_id, "papers": list(papers.values())})
                time.sleep(1.0)
            if not capture:
                continue
            try:
                problem = None if args.dry_run else unusable(pdf_path)
            except corpus.pypdf.errors.PyPdfError as e:
                raise SystemExit(
                    f"{pid}: pypdf cannot read {pdf_path} ({type(e).__name__}). Delete the file to download it "
                    f"again. If that does not help, add the paper to {ledger} to leave it out"
                ) from e
            if problem:
                held[cls] -= 1
                reason, note = problem
                rows = json.loads(ledger.read_text(encoding="utf-8")) if ledger.is_file() else []
                write_json(ledger, [*rows, {"paper_id": pid, "reason": reason, "note": note}])
                print(f"excluded {cls} {pid}: {reason} ({note})")
    print(f"wrote {out_path} ({len(papers)} papers)")
    if capture:
        select(out_dir, pools, args.seed)  # carry the new exclusions into selection.json
        for cls, n in held.items():
            if n < args.per_class:
                raise SystemExit(
                    f"{cls}: only {n} of {args.per_class} usable papers in the first {MAX_CANDIDATES} candidates"
                )
    return 0


if __name__ == "__main__":
    sys.exit(main())
