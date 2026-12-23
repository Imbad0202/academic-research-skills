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

Lists the accepted and rejected pools, runs `assemble_calibration_corpus.py
select` on them, and downloads candidates in that order until each class has N
PDFs whose page 1 still shows the anonymous submission layout. Any other PDF,
such as an early camera-ready one, goes to <out>/exclusions.json and the next
candidate takes its place. The same command again continues where it stopped
and honours rows added to exclusions.json by hand.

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


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def val(content: dict, key: str, default=None):
    v = content.get(key)
    if isinstance(v, dict) and "value" in v:
        return v["value"]
    return v if v is not None else default


def fetch_one(client, venue_id: str, paper_id: str, pdf_dir: Path, dry: bool) -> dict:
    note = client.get_note(paper_id)
    c = note.content
    title = val(c, "title")
    venue_string = val(c, "venue")
    venueid = val(c, "venueid")
    if venueid and not venueid.startswith(venue_id):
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

    pdf_url = f"https://openreview.net/pdf?id={paper_id}"
    pdf_path = pdf_dir / f"{paper_id}.pdf"
    if not dry:
        if not pdf_path.is_file():
            data = client.get_attachment("pdf", paper_id)
            if not data or data[:4] != b"%PDF":
                raise SystemExit(f"{paper_id}: attachment is not a PDF ({len(data or b'')} bytes)")
            part = pdf_path.with_suffix(".part")  # a cut-off write must not pass for the PDF
            part.write_bytes(data)
            part.replace(pdf_path)
    return {
        "paper_id": paper_id,
        "number": number,
        "title": title,
        "venue_string": venue_string,
        "venueid": venueid,
        "decision_note_id": dec.id,
        "decision_raw": decision_raw,
        "pdf_url": pdf_url,
        "retrieved_at": utcnow(),
    }


def fetch_pools(client, venue_id: str, paths: dict[str, Path]) -> None:
    # Once decisions are posted, a submission's venueid is the venue itself
    # (accepted) or its Rejected_Submission partition.
    venueids = {"accepted": venue_id, "rejected": f"{venue_id}/Rejected_Submission"}
    for cls, path in paths.items():
        notes = client.get_all_notes(content={"venueid": venueids[cls]})
        if not notes:
            raise SystemExit(f"no papers under venueid {venueids[cls]}: decisions not posted there yet?")
        rows = [{"id": n.id, "number": n.number, "venue": val(n.content, "venue")} for n in notes]
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def select(out_dir: Path, pools: dict[str, Path], seed: str, depth: int) -> dict:
    out_path = out_dir / "selection.json"
    ledger = out_dir / "exclusions.json"
    corpus.main(
        [
            "select", "--accepted-pool", str(pools["accepted"]),
            "--rejected-pool", str(pools["rejected"]), "--seed", seed,
            "--candidate-depth", str(depth), "--ids-out-dir", str(out_dir / "corpus"),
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
    ap.add_argument("--per-class", type=int, default=8)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--dry-run", action="store_true", help="metadata only, no PDF download")
    args = ap.parse_args(argv)
    capture = args.selection is None
    if capture and not (args.venue_id and args.seed):
        ap.error("give --venue-id and --seed to capture a venue, or --selection to reconstruct one")
    venue_id = args.venue_id or VENUE_ID

    out_dir = Path(args.out or Path.home() / "ars-calibration-corpus" / venue_id.replace("/", "-"))
    pdf_dir = Path(args.pdf_dir or out_dir / "pdfs")
    if pdf_dir.resolve().is_relative_to(REPO_ROOT):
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
    ledger = out_dir / "exclusions.json"
    if capture:
        pools = {cls: out_dir / f"pool_{cls}.json" for cls in corpus.CLASSES}
        if not all(path.is_file() for path in pools.values()):
            fetch_pools(client, venue_id, pools)
        depth = args.per_class * 10
        sel = select(out_dir, pools, args.seed, depth)
    else:
        sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    excluded = {row["paper_id"] for row in sel["exclusions_applied"]}

    out_path = out_dir / "fetched_metadata.json"
    papers: dict[str, dict] = {}
    if out_path.is_file():
        papers = {p["paper_id"]: p for p in json.loads(out_path.read_text(encoding="utf-8"))["papers"]}

    held = dict.fromkeys(corpus.CLASSES, 0)
    for cls in corpus.CLASSES:
        for pid in sel["candidates"][cls]:
            if held[cls] == args.per_class:
                break
            if pid in excluded:
                continue
            if not corpus.PAPER_ID_RE.match(pid):  # ids become file names below
                raise SystemExit(f"malformed paper id in selection: {pid!r}")
            held[cls] += 1
            if args.only and pid not in args.only:
                continue
            pdf_path = pdf_dir / f"{pid}.pdf"
            if pid in papers and (args.dry_run or pdf_path.is_file()):
                print(f"skip {cls} {pid} (cached)")
            else:
                rec = fetch_one(client, venue_id, pid, pdf_dir, args.dry_run)
                papers[pid] = rec
                size = pdf_path.stat().st_size if pdf_path.is_file() else None
                print(f"ok   {cls} {pid} n={rec['number']} decision={rec['decision_raw']!r} pdf_bytes={size}")
                out_path.write_text(
                    json.dumps({"venue_id": venue_id, "papers": list(papers.values())}, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                time.sleep(1.0)
            if capture and not args.dry_run:
                tells = corpus.layout_tells(corpus.first_page_text(pdf_path))
                if tells != corpus.SUBMISSION_LAYOUT:
                    held[cls] -= 1
                    note = "page 1: " + ", ".join(f"{sig}={hit}" for sig, hit in tells.items())
                    rows = json.loads(ledger.read_text(encoding="utf-8")) if ledger.is_file() else []
                    rows.append({"paper_id": pid, "reason": "not_submission_layout", "note": note})
                    ledger.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
                    print(f"excluded {cls} {pid}: not the anonymous submission layout ({note})")
    print(f"wrote {out_path} ({len(papers)} papers)")
    if capture:
        select(out_dir, pools, args.seed, depth)  # carry the new exclusions into selection.json
        for cls, n in held.items():
            if n < args.per_class:
                raise SystemExit(f"{cls}: only {n} of {args.per_class} usable papers in the first {depth} candidates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
