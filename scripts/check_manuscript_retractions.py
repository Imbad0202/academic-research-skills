#!/usr/bin/env python3
"""Opt-in advisory retraction check for the DOIs a reviewed manuscript cites (#1108).

The user writes the list file; the script never reads the manuscript. ``check``
reads ``--list`` and looks up ONLY the DOIs in it with OpenAlex
(``openalex_client.py``) and Crossref (``crossref_client.py``), through
``retraction_status.py``. Lookups run live, one after another, and read or
write no cache.

List file: blank lines and lines starting with ``#`` are ignored (a leading
byte order mark is dropped). Every other line is ``<doi>`` or
``<doi><whitespace><note>``: the DOI is the first whitespace-free field (a
``doi.org`` resolver URL has its query and fragment removed and its path
percent-decoded once), and only that DOI is sent. The note, such as the
reference label and where the manuscript relies on the work, is never sent; the
report shows it next to the DOI wherever it lists that DOI. Only a line feed,
a carriage return, or both end a line. A line whose first field is not a valid DOI is reported
by its line number and a fixed reason only; its text is never copied into the
report.

``check --dry-run`` reads the list the same way, prints each DOI exactly as
``check`` would send it (normalized, after de-duplication), one per line, then
the list lines it could not read, the way the report lists them. It looks
nothing up and creates no client, so the user can approve exactly the DOIs
that will be sent.

Rules the report keeps:
- It covers only the DOIs in the list file, and says that references not in
  the list, including references without a DOI, were not checked.
- Unknown stays unknown. A missing ``is_retracted`` flag, an unavailable or
  unreadable index, or no record anywhere is never read as "not retracted".
  When either index could not be read for a DOI, or OpenAlex returned a record
  without an ``is_retracted`` flag, the run is partial and the row names that
  index.
- When one index has no record and the other gives a verdict, the verdict
  rests on that index alone; every such DOI is listed with its note, as
  OpenAlex-only or Crossref-only.
- A retracted or disputed DOI is listed with its note, so the author can judge
  the effect. The script does not decide the effect.

Exit 0: the check finished (the report may say the coverage is partial).
Exit 2: ``STOP: ...`` on stderr; nothing was checked.
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from crossref_client import CrossrefClient, CrossrefUnavailable
    from openalex_client import OpenAlexClient, OpenAlexUnavailable, _FIELDS as _OA_FIELDS
    from retraction_status import CACHE_REVALIDATE_DAYS, normalize_doi, resolve_retraction_signal
except ImportError:  # pragma: no cover - namespace import
    from scripts.crossref_client import CrossrefClient, CrossrefUnavailable
    from scripts.openalex_client import OpenAlexClient, OpenAlexUnavailable, _FIELDS as _OA_FIELDS
    from scripts.retraction_status import (
        CACHE_REVALIDATE_DAYS,
        normalize_doi,
        resolve_retraction_signal,
    )

LANGS = ("en", "zh-TW")
# A DOI in the list file may hold any printable character (CJK included).
_FIELD_BODY = r"[^\s\x00-\x1f\x7f<>\"{}|\\^`\[\]]+"
_RESOLVER_RE = re.compile(r"^https?://(?:dx\.)?doi\.org/", re.IGNORECASE)
_DOI_FIELD = re.compile(r"10\.[0-9]{4,9}/" + _FIELD_BODY)
_MD_SPECIAL = re.compile(r"([\\`*_\[\]|~])")
_STATUSES = ("retracted", "disputed", "reinstated", "not_retracted", "unknown")


class Stop(Exception):
    """Unrecoverable setup or I/O problem; the script exits 2."""


_TEXT: dict[str, dict[str, Any]] = {
    "en": {
        "title": "Retraction check (opt-in script output, not a reviewer finding; #1108)",
        "coverage": "DOIs checked: {n} ({state}). Retracted: {retracted}; disputed: {disputed}; reinstated: {reinstated}; not retracted: {not_retracted}; unknown: {unknown}.",
        "state": {"checked": "complete", "partial": "partial"},
        "invalid": "Not read (these list lines are not blank, not `#` comments, and do not start with a DOI; their text is not repeated here):",
        "invalid_row": "- list line {line} (does not start with a valid DOI)",
        "none": "No DOIs were listed to check.",
        "scope": (
            "This check covers only the DOIs in the list file. "
            "References not in the list, including references without a DOI, were not checked."
        ),
        "retracted": "Retracted (check how the manuscript relies on each work):",
        "disputed": "Disputed (OpenAlex and Crossref disagree, or one index reports conflicting retraction events):",
        "reinstated": "Reinstated (retracted earlier, reinstated later):",
        "oa_only": "OpenAlex-only verdicts (Crossref has no record, as for many DataCite DOIs; {n} DOI(s)):",
        "cr_only": "Crossref-only verdicts (OpenAlex has no record; {n} DOI(s)):",
        "unknown_head": "Unknown status (no index settled it; this is not \"not retracted\"; {n} DOI(s)):",
        "degraded_head": "One index gave no verdict (not retracted in the other index; {n} DOI(s)):",
        "verdict": {"retracted": "retracted", "disputed": "disputed", "reinstated": "reinstated",
                    "not_retracted": "not retracted", "unknown": "unknown"},
        "detail": {"degraded": "unavailable or unreadable", "no_record": "no record", "missing_flag": "flag missing"},
        "no_location": "no note given",
        "dated": "event date {date}",
        "note": (
            "Each row repeats the note the list file gives for its DOI, so the author can judge the effect of a "
            "retracted work; this check does not decide the effect and does not change the decision, "
            "consensus counts, or Revision Roadmap."
        ),
    },
    "zh-TW": {
        "title": "撤稿狀態查核（選擇性啟用之腳本輸出，不是審稿意見；#1108）",
        "coverage": "已查 DOI：{n} 筆（{state}）。已撤稿：{retracted}；索引分歧：{disputed}；已恢復：{reinstated}；未見撤稿：{not_retracted}；狀態不明：{unknown}。",
        "state": {"checked": "完整", "partial": "部分"},
        "invalid": "未讀取（這些清單行非空白、非 `#` 註解，且不以 DOI 開頭；此處不重複其內容）：",
        "invalid_row": "- 清單第 {line} 行（開頭不是有效的 DOI）",
        "none": "清單中沒有待查的 DOI。",
        "scope": "本查核只涵蓋清單檔中的 DOI；未列入清單的參考文獻，包括沒有 DOI 的參考文獻，均未查核。",
        "retracted": "已撤稿（請確認稿件如何依賴這些文獻）：",
        "disputed": "索引分歧（OpenAlex 與 Crossref 結果不一致，或單一索引內的撤稿事件互相矛盾）：",
        "reinstated": "已恢復（曾撤稿，後來恢復）：",
        "oa_only": "僅依 OpenAlex 判定（Crossref 查無紀錄，DataCite DOI 常見此情形；共 {n} 筆）：",
        "cr_only": "僅依 Crossref 判定（OpenAlex 查無紀錄；共 {n} 筆）：",
        "unknown_head": "狀態不明（兩個索引都未給出判定；這不等於「未撤稿」；共 {n} 筆）：",
        "degraded_head": "有一個索引未給出判定（另一個索引未見撤稿；共 {n} 筆）：",
        "verdict": {"retracted": "已撤稿", "disputed": "分歧", "reinstated": "已恢復",
                    "not_retracted": "未見撤稿", "unknown": "不明"},
        "detail": {"degraded": "無法使用或無法讀取", "no_record": "查無紀錄", "missing_flag": "缺少旗標"},
        "no_location": "未提供備註",
        "dated": "事件日期 {date}",
        "note": (
            "每一列附上清單檔為該 DOI 所寫的備註，供作者自行評估已撤稿文獻的影響；"
            "此查核不判斷影響，也不改變審稿決定、共識計數或修訂路線圖。"
        ),
    },
}


def _parse_doi_field(token: str) -> str | None:
    """Normalize and validate the DOI field of a list line, or a doi.org resolver URL."""
    resolver = _RESOLVER_RE.match(token)
    if resolver:
        body = urllib.parse.unquote(re.split(r"[#?]", token[resolver.end():], maxsplit=1)[0])
        if not body.lower().startswith("10."):
            return None
    else:
        body = token
    doi = normalize_doi(body)
    if doi is None or not _DOI_FIELD.fullmatch(doi):
        return None
    return doi


def _read_utf8(path: Path, what: str) -> str:
    """Read a UTF-8 file. Errors name the path and the failure, never the file's content."""
    try:
        with open(path, "rb") as src:
            raw = src.read()
    except OSError as exc:
        raise Stop(f"cannot read {what} {path}: {exc.strerror or type(exc).__name__}") from None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Stop(f"cannot read {what} {path}: not valid UTF-8 (error at byte {exc.start})") from None


# ---------------------------------------------------------------------------
# check: the user's list -> live lookups -> report
# ---------------------------------------------------------------------------


# A list line ends only at LF, CRLF or CR: str.splitlines() would also split at a form feed or U+2028
# inside a note and send what follows as a DOI.
_LINE_END = re.compile(r"\r\n|\r|\n")


def parse_list(text: str) -> tuple[list[dict[str, Any]], list[int]]:
    """Return ``(entries, invalid)``: distinct DOIs with their notes, and the numbers of unreadable lines.

    The DOI is the first whitespace-free field of a line and must be a whole DOI (a ``doi.org`` URL
    has its query and fragment stripped and its path decoded once). The rest of the line is a note:
    it is never sent, and the report shows it wherever it lists that DOI. Only LF, CRLF and CR
    end a line, so a form feed or a Unicode line separator inside a note stays in the note.
    """
    entries: dict[str, dict[str, Any]] = {}
    invalid: list[int] = []
    for lineno, raw in enumerate(_LINE_END.split(text.removeprefix("\ufeff")), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split(None, 1)
        doi = _parse_doi_field(fields[0])
        if doi is None:
            invalid.append(lineno)
            continue
        entry = entries.setdefault(doi, {"doi": doi, "locations": []})
        note = fields[1].strip() if len(fields) > 1 else ""
        if note and note not in entry["locations"]:
            entry["locations"].append(note)
    return list(entries.values()), invalid


def _openalex(client: Any, doi: str) -> tuple[dict[str, Any], str]:
    try:
        data = client._get(f"/works/doi:{urllib.parse.quote(doi, safe='')}", {"select": _OA_FIELDS})
    except (OpenAlexUnavailable, OSError, ValueError):
        return {"status": "degraded"}, "degraded"
    if not isinstance(data, dict):  # an unreadable body is not "no record"
        return {"status": "degraded"}, "degraded"
    if not data:  # the client returns {} for a 404
        return {"status": "checked", "record": {}}, "no_record"
    if normalize_doi(data.get("doi")) != doi:  # no DOI, or a record for another work
        return {"status": "degraded"}, "degraded"
    if not isinstance(data.get("is_retracted"), bool):
        return {"status": "checked", "record": data}, "missing_flag"
    return {"status": "checked", "record": data}, "ok"


def _crossref(client: Any, doi: str) -> tuple[dict[str, Any], str]:
    try:
        data = client._get(f"/works/{urllib.parse.quote(doi, safe='')}", {})
    except (CrossrefUnavailable, OSError, ValueError):
        return {"status": "degraded"}, "degraded"
    if not isinstance(data, dict):  # an unreadable body is not "no record"
        return {"status": "degraded"}, "degraded"
    if not data:  # the client returns {} for a 404
        return {"status": "checked", "records": []}, "no_record"
    message = data.get("message")
    if not isinstance(message, dict) or normalize_doi(message.get("DOI")) != doi:
        return {"status": "degraded"}, "degraded"
    return {"status": "checked", "records": [message]}, "ok"


# An index that could not be read, or an OpenAlex record without an is_retracted flag, gave no verdict.
_NO_VERDICT = ("degraded", "missing_flag")


def _gave_no_verdict(item: dict[str, Any]) -> bool:
    return item["openalex"]["detail"] in _NO_VERDICT or item["crossref"]["detail"] in _NO_VERDICT


def build_report(
    list_path: Path,
    clients: Callable[[], tuple[Any, Any]] = lambda: (OpenAlexClient(), CrossrefClient()),
    now: datetime | None = None,
) -> dict[str, Any]:
    entries, invalid = parse_list(_read_utf8(list_path, "list file"))
    items: list[dict[str, Any]] = []
    if entries:
        oa_client, cr_client = clients()
        moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        stamp = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
        stale = (moment + timedelta(days=CACHE_REVALIDATE_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for number, entry in enumerate(entries, start=1):
            oa_env, oa_detail = _openalex(oa_client, entry["doi"])
            cr_env, cr_detail = _crossref(cr_client, entry["doi"])
            signal = resolve_retraction_signal(
                {"citation_key": f"manuscript-doi-{number}", "doi": entry["doi"]},
                openalex=oa_env,
                crossref=cr_env,
                checked_at=stamp,
                recorded_at=stamp,
                stale_after=stale,
            )
            ctx = signal["retraction_context"]
            seen = {o["resolver"]: o["verdict"] for o in ctx["resolver_observations"]}
            items.append({
                "doi": entry["doi"],
                "locations": entry["locations"],
                "status": ctx["effective_status"],
                "event_date": ctx["retraction_event_date"],
                "openalex": {"verdict": seen["OpenAlex"], "detail": oa_detail},
                "crossref": {"verdict": seen["Crossref"], "detail": cr_detail},
                "openalex_only": cr_detail == "no_record" and seen["OpenAlex"] != "unknown",
                "crossref_only": oa_detail == "no_record" and seen["Crossref"] != "unknown",
            })
    partial = bool(invalid) or any(i["status"] == "unknown" or _gave_no_verdict(i) for i in items)
    return {"state": "partial" if partial else "checked", "items": items, "invalid": invalid}


def _cell(value: str) -> str:
    """Escape untrusted text so it renders as literal Markdown."""
    value = " ".join(value.split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return _MD_SPECIAL.sub(r"\\\1", value)


def _code(value: str) -> str:
    """Render text as a Markdown code span: no backslash escapes, a fence longer than any backtick run."""
    value = " ".join(value.split())
    longest = max((len(run) for run in re.findall(r"`+", value)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if value.startswith("`") or value.endswith("`") else ""
    return f"{fence}{pad}{value}{pad}{fence}"


def _side(side: dict[str, str], t: dict[str, Any]) -> str:
    text = t["verdict"][side["verdict"]]
    if side["verdict"] == "unknown" and side["detail"] in t["detail"]:
        text += f" ({t['detail'][side['detail']]})"
    return text


def _row(item: dict[str, Any], t: dict[str, Any]) -> str:
    where = _cell("; ".join(item["locations"])) if item["locations"] else t["no_location"]
    row = f"- {_code(item['doi'])} ({where}): OpenAlex {_side(item['openalex'], t)}; Crossref {_side(item['crossref'], t)}"
    if item["event_date"]:
        row += "; " + t["dated"].format(date=_cell(item["event_date"]))
    return row + "."


def render(report: dict[str, Any], lang: str = "en") -> str:
    t = _TEXT[lang]
    items, invalid = report["items"], report["invalid"]
    lines = [t["title"]]
    if items or invalid:
        counts = {k: sum(1 for i in items if i["status"] == k) for k in _STATUSES}
        lines.append(t["coverage"].format(n=len(items), state=t["state"][report["state"]], **counts))
    else:
        lines.append(t["none"])
    lines.append(t["scope"])
    if invalid:
        lines += ["", t["invalid"]] + [t["invalid_row"].format(line=n) for n in invalid]
    groups = [
        (t["retracted"], [i for i in items if i["status"] == "retracted"]),
        (t["disputed"], [i for i in items if i["status"] == "disputed"]),
        (t["reinstated"], [i for i in items if i["status"] == "reinstated"]),
    ]
    oa_only = [i for i in items if i["openalex_only"]]
    cr_only = [i for i in items if i["crossref_only"]]
    unknown = [i for i in items if i["status"] == "unknown"]
    # Retracted, disputed, reinstated, and unknown rows already show an index with no verdict; list the rest here.
    degraded = [i for i in items if i["status"] == "not_retracted" and _gave_no_verdict(i)]
    groups.append((t["oa_only"].format(n=len(oa_only)), oa_only))
    groups.append((t["cr_only"].format(n=len(cr_only)), cr_only))
    groups.append((t["degraded_head"].format(n=len(degraded)), degraded))
    groups.append((t["unknown_head"].format(n=len(unknown)), unknown))
    for heading, rows in groups:
        if rows:
            lines += ["", heading] + [_row(i, t) for i in rows]
    return "\n".join(lines + ["", t["note"]])


def render_dry_run(entries: list[dict[str, Any]], invalid: list[int], lang: str = "en") -> str:
    """The DOIs ``check`` would send, one per line, then the list lines it could not read."""
    t = _TEXT[lang]
    lines = [entry["doi"] for entry in entries]
    if invalid:
        lines += ([""] if lines else []) + [t["invalid"]] + [t["invalid_row"].format(line=n) for n in invalid]
    return "\n".join(lines)


def main(argv: list[str] | None = None, clients: Callable[[], tuple[Any, Any]] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Opt-in advisory retraction check for manuscript DOIs (#1108).")
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="Look up only the DOIs in the list file the user wrote.")
    p_check.add_argument("--list", dest="list_path", type=Path, required=True)
    p_check.add_argument("--lang", choices=LANGS, default="en")
    p_check.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the DOIs check would send, one per line, and the list lines it could not read; look nothing up.",
    )
    args = parser.parse_args(argv)
    try:
        if args.dry_run:
            entries, invalid = parse_list(_read_utf8(args.list_path, "list file"))
            print(render_dry_run(entries, invalid, args.lang))
            return 0
        kwargs = {"clients": clients} if clients else {}
        print(render(build_report(args.list_path, **kwargs), args.lang))
        return 0
    except Stop as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
