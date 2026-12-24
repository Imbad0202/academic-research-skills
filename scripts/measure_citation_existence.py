"""Measure the citation gate on references whose answer is known (#1234, part 1).

Operator tool (network, no model, no cost, no CI path). It samples genuine
records from Crossref, OpenAlex and DataCite, makes faulty references from the
Crossref ones, runs `verification_gate.verify_citation` on all of them without
the cache, and counts the verdicts per kind.

  python3 scripts/measure_citation_existence.py --out DIR [--per-kind 50]

DIR gets items.json (the references), results.jsonl (one summary per reference)
and report.json. The same command again continues where it stopped. A lookup
that an index did not answer is not counted: it is tried again on the next run,
and the run stops after 5 in a row, for example when OpenAlex's free daily
budget is used up. The default size takes about an hour of waiting and, without
OPENALEX_API_KEY, about two days of that budget.

Compare two versions of the gate on the same references:

  python3 scripts/measure_citation_existence.py --out NEW --items OLD/items.json

DIR must be outside the repository: the faulty references join real people to
works they did not write.

Limits. The genuine references come from services that the gate itself asks,
with the title as the service has it, so the result for them is a best case.
Titles with markup, such as an italic species name, are not sampled.
OpenAlex gives author names as one string, so the family name in the
non-English references is a guess (the last word); the gate reads it only for
DataCite and JaLC DOIs. Semantic Scholar is asked only when S2_API_KEY is set,
because it refuses most requests without a key; otherwise it counts as
unreachable. Keep the key set, or not set, for all runs on one DIR.
"""
from __future__ import annotations

import argparse
import html
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Callable

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

# The exception classes as the gate sees them, whichever way it imported them.
from verification_gate import (  # noqa: E402
    DoiAuthorityUnavailable, SemanticScholarUnavailable, exact_normalized_title, verify_citation,
)
from verify_passport import _real_clients  # noqa: E402

REPO_ROOT = SCRIPTS.parent
MAX_UNANSWERED = 5
PER_KIND = range(10, 501)  # sampling stops after 10 requests of up to 100 records
FAULTY_KINDS = (
    "fake_doi_fake_title", "real_doi_fake_title", "doi_of_another_work",
    "wrong_year", "wrong_authors",
)
_CJK_TITLE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]{8,}")


def get_json(url: str) -> dict[str, Any]:
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "ARS-measurement/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:  # nosec B310
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or attempt == 2:
                raise
        except (OSError, ValueError):
            if attempt == 2:
                raise
        time.sleep(3 * (attempt + 1))
    raise AssertionError("unreachable")


def _record(stratum: str, title: Any, doi: Any, year: Any, families: list[Any]) -> dict | None:
    """A usable reference, or None.

    Skipped: short titles such as "Editorial", which name many works; titles
    with < or >, where markup and comparison signs cannot be told apart; and
    records without a family name for the first author, whom the gate reads.
    """
    title = " ".join(html.unescape(title or "").split())
    names = [(family or "").strip() for family in families]
    authors = [{"family": name} for name in names if name]
    if not (doi and year and names and names[0]) or "<" in title or ">" in title:
        return None
    if len(title.split()) < 4 and not _CJK_TITLE.search(title):
        return None
    return {"kind": "genuine", "stratum": stratum, "title": title, "doi": doi,
            "year": year, "authors": authors}


def _crossref(stratum: str, work_type: str, fetch: Callable) -> list[dict | None]:
    data = fetch("https://api.crossref.org/works?" + urllib.parse.urlencode({
        "sample": 100, "filter": f"type:{work_type},from-pub-date:2005",
        "select": "DOI,title,author,issued"}))
    return [
        _record(stratum, (m.get("title") or [""])[0], m.get("DOI"),
                (((m.get("issued") or {}).get("date-parts") or [[]])[0] or [None])[0],
                [a.get("family") for a in m.get("author") or []])
        for m in data["message"]["items"]
    ]


def _openalex(stratum: str, language: str, fetch: Callable) -> list[dict | None]:
    data = fetch("https://api.openalex.org/works?" + urllib.parse.urlencode({
        "filter": f"language:{language},has_doi:true,type:article", "sample": 100,
        "seed": random.randrange(10**6), "per-page": 100}))
    out = []
    for m in data["results"]:
        names = [(a.get("author") or {}).get("display_name") for a in m.get("authorships") or []]
        out.append(_record(
            stratum, m.get("title"), (m.get("doi") or "").removeprefix("https://doi.org/"),
            m.get("publication_year"), [n.split()[-1] if n and n.strip() else "" for n in names]))
    return out


def _datacite(stratum: str, resource_type: str, fetch: Callable) -> list[dict | None]:
    data = fetch("https://api.datacite.org/dois?" + urllib.parse.urlencode({
        "random": "true", "resource-type-id": resource_type, "page[size]": 100}))
    return [
        _record(stratum, ((m.get("titles") or [{}])[0]).get("title"), m.get("doi"), m.get("publicationYear"),
                [(c.get("familyName") or "").strip() or (c.get("name") or "").split(",")[0] for c in m.get("creators") or []])
        for m in (row["attributes"] for row in data["data"])
    ]


def strata(n: int) -> list[tuple[str, Callable, str, int]]:
    """(stratum, sampler, sampler argument, size): n from Crossref, n non-English, n from DataCite."""
    return [
        ("crossref_article", _crossref, "journal-article", n - 2 * (n // 5)),
        ("crossref_chapter", _crossref, "book-chapter", n // 5),
        ("crossref_proceedings", _crossref, "proceedings-article", n // 5),
        ("non_english_zh", _openalex, "zh", n - 2 * (n // 3)),
        ("non_english_ja", _openalex, "ja", n // 3),
        ("non_english_es", _openalex, "es", n // 3),
        ("datacite_text", _datacite, "text", n),
    ]


def sample_genuine(per_kind: int, fetch: Callable) -> list[dict]:
    found: dict[str, dict] = {}  # by DOI, so that no work is in two strata
    for stratum, sampler, arg, size in strata(per_kind):
        wanted = len(found) + size
        for _ in range(10):  # each request gives up to 100 random records
            for record in sampler(stratum, arg, fetch):
                if record and len(found) < wanted:
                    found.setdefault(record["doi"].lower(), record)
            if len(found) == wanted:
                break
        else:
            raise SystemExit(f"{stratum}: too few usable records after 10 requests; run the command again")
    return list(found.values())


def _unregistered_doi(like: str, rng: random.Random, fetch: Callable) -> str:
    """A DOI with a real prefix that the handle system says does not exist."""
    for _ in range(5):
        suffix = "".join(rng.choice("abcdefghjkmnpqrstuvwxyz0123456789") for _ in range(11))
        doi = f"{like.split('/')[0]}/{suffix}"
        try:
            fetch(f"https://doi.org/api/handles/{doi}")
        except urllib.error.HTTPError as e:
            if e.code != 404 or json.load(e).get("responseCode") != 100:  # 100: handle not found
                raise
            return doi
    raise SystemExit("no unregistered DOI found in 5 tries")


def _splice(a: str, b: str) -> str:
    """The first half of one title and the second half of another."""
    x, y, joint = a.split(), b.split(), " "
    if min(len(x), len(y)) < 4:  # a title without spaces between the words
        x, y, joint = list(a), list(b), ""
    return joint.join(x[: (len(x) + 1) // 2] + y[len(y) // 2:])


def _families(item: dict) -> set[str]:
    return {author["family"].casefold() for author in item["authors"]}


def make_faulty(genuine: list[dict], n: int, rng: random.Random, fetch: Callable) -> list[dict]:
    source = [g for g in genuine if g["stratum"].startswith("crossref")]
    rng.shuffle(source)
    items = []
    for a in source[:n]:
        others = [g for g in source if not exact_normalized_title(g["title"], a["title"])
                  and _families(g).isdisjoint(_families(a))]
        for _ in range(20):
            if len(others) < 2:
                raise SystemExit("too few different Crossref records; run the command again")
            b, c = rng.sample(others, 2)
            spliced = _splice(a["title"], b["title"]), _splice(b["title"], c["title"])
            if not any(exact_normalized_title(title, g["title"]) for title in spliced for g in genuine):
                break
        else:
            raise SystemExit("the joined titles are real titles; run the command again")
        items += [
            {**a, "kind": "fake_doi_fake_title", "doi": _unregistered_doi(a["doi"], rng, fetch),
             "title": spliced[0]},
            {**a, "kind": "real_doi_fake_title", "title": spliced[1]},
            {**b, "kind": "doi_of_another_work", "doi": a["doi"]},
            {**a, "kind": "wrong_year", "year": a["year"] - 6},
            {**a, "kind": "wrong_authors", "authors": b["authors"]},
        ]
    return items


def build_items(per_kind: int, rng: random.Random, fetch: Callable = get_json) -> list[dict]:
    genuine = sample_genuine(per_kind, fetch)
    items = genuine + make_faulty(genuine, per_kind, rng, fetch)
    return [{"id": f"{i:04d}", **item} for i, item in enumerate(items)]


class _NoSemanticScholar:
    def lookup_with_match_source(self, *_args, **_kwargs):
        raise SemanticScholarUnavailable("not asked: S2_API_KEY is not set")

    lookup = lookup_with_match_source


class _WatchedAuthority:
    """Remembers a failed call: the gate reports an outage and an empty record alike."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.failed = False

    def _call(self, method: str, *args: str) -> Any:
        try:
            return getattr(self._client, method)(*args)
        except DoiAuthorityUnavailable:
            self.failed = True
            raise

    def registration_agency(self, doi: str) -> Any:
        return self._call("registration_agency", doi)

    def metadata(self, doi: str, agency: str) -> Any:
        return self._call("metadata", doi, agency)


def run(items: list[dict], results: Path, clients: dict, asked: tuple[str, ...]) -> None:
    clients = {**clients, "doi_authority": _WatchedAuthority(clients["doi_authority"])}
    rows = read_results(results)
    if any(row["asked"] != list(asked) for row in rows):
        raise SystemExit(f"{results} was measured with another S2_API_KEY setting; restore it or use a new --out")
    _replace(results, "".join(_line(row) for row in rows))  # without a cut-off last line
    done = {row["id"] for row in rows}
    streak = 0
    for item in items:
        if item["id"] in done:
            continue
        entry = {key: item[key] for key in ("title", "doi", "year", "authors")}
        entry.update(citation_key=item["id"], source_pointer=f"https://doi.org/{item['doi']}",
                     obtained_via="other")
        clients["doi_authority"].failed = False
        summary = verify_citation(entry, clients, ref_slug=item["id"], cache=None)
        missing = [name for name in asked if summary["resolver_outcomes"][name]["status"] == "unreachable"]
        if clients["doi_authority"].failed:
            missing.append("doi_authority")
        if missing:
            print(f"{item['id']}: no answer from {', '.join(missing)}", file=sys.stderr)
            streak += 1
            if streak == MAX_UNANSWERED:
                print("Stopped. Run the same command later to continue.", file=sys.stderr)
                return
            continue
        streak = 0
        with results.open("a", encoding="utf-8") as f:
            f.write(_line({"id": item["id"], "asked": asked, "summary": summary}))


def _replace(path: Path, text: str) -> None:
    """Write the whole file or leave the old one."""
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    part.replace(path)


def _line(row: dict) -> str:
    return json.dumps(row) + "\n"


def read_results(path: Path) -> list[dict]:
    """The finished lines. A run that was stopped while writing leaves a last line without a newline."""
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n")[:-1]]


def report(items: list[dict], rows: list[dict], asked: tuple[str, ...]) -> dict:
    by_id = {row["id"]: row["summary"] for row in rows}
    kinds: dict[str, dict] = {}
    for item in items:
        name = f"genuine/{item['stratum']}" if item["kind"] == "genuine" else item["kind"]
        cell = kinds.setdefault(name, {"n": 0, "not_measured": 0, "lookup_verified": Counter(),
                                       "doi_not_matched_by_any_index": 0})
        summary = by_id.get(item["id"])
        if summary is None:
            cell["not_measured"] += 1
            continue
        cell["n"] += 1
        cell["lookup_verified"][summary["lookup_verified"]] += 1
        cell["doi_not_matched_by_any_index"] += not summary["doi_authority"]["index_doi_match"]
    return {"indexes_asked": list(asked), "kinds": kinds}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-kind", type=int, default=50, help="references per kind, 10 to 500 (default 50)")
    parser.add_argument("--items", type=Path, help="reuse the items.json of an earlier run")
    args = parser.parse_args(argv)
    out = args.out.expanduser().resolve()
    if out.is_relative_to(REPO_ROOT):
        parser.error(f"--out is inside the repository: {out}")
    if args.per_kind not in PER_KIND:
        parser.error("--per-kind must be from 10 to 500")

    given = json.loads(args.items.expanduser().read_text(encoding="utf-8")) if args.items else None
    items_path, results = out / "items.json", out / "results.jsonl"
    if items_path.exists():
        items = json.loads(items_path.read_text(encoding="utf-8"))
        if given is not None and given != items:
            parser.error(f"{items_path} holds other references; use a new --out")
    elif results.exists():
        parser.error(f"{results} has no items.json next to it; use a new --out")
    else:
        items = given if given is not None else build_items(args.per_kind, random.Random())
        out.mkdir(parents=True, exist_ok=True)
        _replace(items_path, json.dumps(items, ensure_ascii=False, indent=1))

    clients = _real_clients()
    asked: tuple[str, ...] = ("crossref", "openalex")
    if clients["semantic_scholar"]._api_key:
        asked += ("semantic_scholar",)
    else:
        clients["semantic_scholar"] = _NoSemanticScholar()
    report_path = out / "report.json"
    report_path.unlink(missing_ok=True)  # a stopped run must not leave the counts of the run before
    run(items, results, clients, asked)

    summary = report(items, read_results(results), asked)
    _replace(report_path, json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"indexes asked: {', '.join(asked)}")
    print(f"{'kind':32}{'n':>5}{'true':>6}{'false':>7}{'unresolvable':>14}{'DOI unmatched':>15}{'not measured':>14}")
    for name, cell in summary["kinds"].items():
        verdicts = cell["lookup_verified"]
        print(f"{name:32}{cell['n']:>5}{verdicts['true']:>6}{verdicts['false']:>7}{verdicts['unresolvable']:>14}"
              f"{cell['doi_not_matched_by_any_index']:>15}{cell['not_measured']:>14}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
