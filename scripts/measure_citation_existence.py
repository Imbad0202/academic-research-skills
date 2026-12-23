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
budget is used up. Expect most of an hour for the default size, and
possibly a second day for that budget.

Compare two versions of the gate on the same references:

  python3 scripts/measure_citation_existence.py --out NEW --items OLD/items.json

DIR must be outside the repository: the faulty references join real people to
works they did not write.

Limits. The genuine references come from the indexes that the gate asks, with
the title as the index has it, so the result for them is a best case. Semantic
Scholar is asked only when S2_API_KEY is set, because it refuses most requests
without a key; otherwise it counts as unreachable.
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

from contamination_signals import SemanticScholarUnavailable  # noqa: E402
from verification_gate import verify_citation  # noqa: E402
from verify_passport import _real_clients  # noqa: E402

REPO_ROOT = SCRIPTS.parent
MAX_UNANSWERED = 5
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


def _clean(title: Any) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(title or ""))).strip()


def _record(stratum: str, title: Any, doi: Any, year: Any, authors: list[dict]) -> dict | None:
    """A usable reference, or None. Short titles such as "Editorial" name many works."""
    title = _clean(title)
    if not (doi and year and authors and (len(title.split()) >= 4 or _CJK_TITLE.search(title))):
        return None
    return {"kind": "genuine", "stratum": stratum, "title": title, "doi": doi,
            "year": year, "authors": authors}


def _crossref(stratum: str, work_type: str, fetch: Callable) -> list[dict | None]:
    data = fetch("https://api.crossref.org/works?" + urllib.parse.urlencode({
        "sample": 100, "filter": f"type:{work_type},from-pub-date:2005",
        "select": "DOI,title,author,issued"}))
    return [
        _record(stratum, (m.get("title") or [""])[0], m.get("DOI"),
                ((m.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                [{"family": a["family"], "given": a.get("given", "")}
                 for a in m.get("author") or [] if a.get("family")])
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
            m.get("publication_year"),
            [{"family": n.split()[-1], "given": " ".join(n.split()[:-1])} for n in names if n and n.strip()]))
    return out


def _datacite(stratum: str, resource_type: str, fetch: Callable) -> list[dict | None]:
    data = fetch("https://api.datacite.org/dois?" + urllib.parse.urlencode({
        "random": "true", "resource-type-id": resource_type, "page[size]": 100}))
    return [
        _record(stratum, ((m.get("titles") or [{}])[0]).get("title"), m.get("doi"), m.get("publicationYear"),
                [{"family": c.get("familyName") or c["name"].split(",")[0], "given": c.get("givenName") or ""}
                 for c in m.get("creators") or [] if c.get("name")])
        for m in (row["attributes"] for row in data["data"])
    ]


# (stratum, sampler, sampler argument, share of --per-kind). Each registration
# group (Crossref, non-English, DataCite) adds up to one --per-kind.
STRATA = (
    ("crossref_article", _crossref, "journal-article", 0.6),
    ("crossref_chapter", _crossref, "book-chapter", 0.2),
    ("crossref_proceedings", _crossref, "proceedings-article", 0.2),
    ("non_english_zh", _openalex, "zh", 0.34),
    ("non_english_ja", _openalex, "ja", 0.33),
    ("non_english_es", _openalex, "es", 0.33),
    ("datacite_text", _datacite, "text", 1.0),
)


def sample(stratum: str, sampler: Callable, arg: str, n: int, fetch: Callable) -> list[dict]:
    found: dict[str, dict] = {}
    for _ in range(10):  # each request gives up to 100 random records
        for record in sampler(stratum, arg, fetch):
            if record:
                found.setdefault(record["doi"].lower(), record)
        if len(found) >= n:
            return list(found.values())[:n]
    raise SystemExit(f"{stratum}: only {len(found)} of {n} usable records after 10 requests")


def _unregistered_doi(like: str, rng: random.Random, fetch: Callable) -> str:
    """A DOI with a real prefix that the handle system says does not exist."""
    for _ in range(5):
        suffix = "".join(rng.choice("abcdefghjkmnpqrstuvwxyz0123456789") for _ in range(11))
        doi = f"{like.split('/')[0]}/{suffix}"
        try:
            fetch(f"https://doi.org/api/handles/{doi}")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return doi
            raise
    raise SystemExit("no unregistered DOI found in 5 tries")


def _splice(a: str, b: str) -> str:
    """The first half of one title and the second half of another."""
    x, y = a.split(), b.split()
    return " ".join(x[: (len(x) + 1) // 2] + y[len(y) // 2:])


def make_faulty(genuine: list[dict], n: int, rng: random.Random, fetch: Callable) -> list[dict]:
    source = [g for g in genuine if g["stratum"].startswith("crossref")]
    rng.shuffle(source)
    items = []
    for i in range(n):
        a = source[i % len(source)]
        others = [g for g in source if g["title"].casefold() != a["title"].casefold()
                  and g["authors"][0]["family"].casefold() != a["authors"][0]["family"].casefold()]
        b, c = rng.sample(others, 2)
        items += [
            {**a, "kind": "fake_doi_fake_title", "doi": _unregistered_doi(a["doi"], rng, fetch),
             "title": _splice(a["title"], b["title"])},
            {**a, "kind": "real_doi_fake_title", "title": _splice(b["title"], c["title"])},
            {**b, "kind": "doi_of_another_work", "doi": a["doi"]},
            {**a, "kind": "wrong_year", "year": a["year"] - 6},
            {**a, "kind": "wrong_authors", "authors": b["authors"]},
        ]
    return items


def build_items(per_kind: int, rng: random.Random, fetch: Callable = get_json) -> list[dict]:
    genuine = [record for stratum, sampler, arg, share in STRATA
               for record in sample(stratum, sampler, arg, max(1, round(per_kind * share)), fetch)]
    items = genuine + make_faulty(genuine, per_kind, rng, fetch)
    return [{"id": f"{i:04d}", **item} for i, item in enumerate(items)]


class _NoSemanticScholar:
    def lookup_with_match_source(self, *_args, **_kwargs):
        raise SemanticScholarUnavailable("not asked: S2_API_KEY is not set")

    lookup = lookup_with_match_source


def unanswered(summary: dict, asked: tuple[str, ...]) -> list[str]:
    """The services that were asked and gave no answer, so the verdict is not a measurement."""
    out = [name for name in asked if summary["resolver_outcomes"][name]["status"] == "unreachable"]
    # metadata_unavailable stays a result: it can be the lasting state of a DOI record.
    if (summary.get("doi_authority") or {}).get("reason") == "registration_unavailable":
        out.append("doi_authority")
    return out


def run(items: list[dict], results: Path, clients: dict, asked: tuple[str, ...]) -> None:
    done = {row["id"] for row in read_results(results)}
    streak = 0
    for item in items:
        if item["id"] in done:
            continue
        entry = {key: item[key] for key in ("title", "doi", "year", "authors")}
        entry.update(citation_key=item["id"], source_pointer=f"https://doi.org/{item['doi']}",
                     obtained_via="other")
        summary = verify_citation(entry, clients, ref_slug=item["id"], cache=None)
        missing = unanswered(summary, asked)
        if missing:
            print(f"{item['id']}: no answer from {', '.join(missing)}", file=sys.stderr)
            streak += 1
            if streak == MAX_UNANSWERED:
                print("Stopped. Run the same command later to continue.", file=sys.stderr)
                return
            continue
        streak = 0
        with results.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"id": item["id"], "summary": summary}, ensure_ascii=False) + "\n")


def read_results(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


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
    parser.add_argument("--per-kind", type=int, default=50, help="references per kind (default 50, at least 10)")
    parser.add_argument("--items", type=Path, help="reuse the items.json of an earlier run")
    args = parser.parse_args(argv)
    out = args.out.expanduser().resolve()
    if out.is_relative_to(REPO_ROOT):
        parser.error(f"--out is inside the repository: {out}")
    if args.per_kind < 10:
        parser.error("--per-kind must be at least 10")

    items_path = out / "items.json"
    if items_path.exists():
        if args.items:
            parser.error(f"{items_path} exists; use a new --out with --items")
        items = json.loads(items_path.read_text(encoding="utf-8"))
    else:
        if args.items:
            items = json.loads(args.items.expanduser().read_text(encoding="utf-8"))
        else:
            items = build_items(args.per_kind, random.Random())
        out.mkdir(parents=True, exist_ok=True)
        items_path.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")

    clients = _real_clients()
    asked: tuple[str, ...] = ("crossref", "openalex")
    if clients["semantic_scholar"]._api_key:
        asked += ("semantic_scholar",)
    else:
        clients["semantic_scholar"] = _NoSemanticScholar()
    results = out / "results.jsonl"
    run(items, results, clients, asked)

    summary = report(items, read_results(results), asked)
    (out / "report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"indexes asked: {', '.join(asked)}")
    print(f"{'kind':32}{'n':>5}{'true':>6}{'false':>7}{'unresolvable':>14}{'DOI unmatched':>15}{'not measured':>14}")
    for name, cell in summary["kinds"].items():
        verdicts = cell["lookup_verified"]
        print(f"{name:32}{cell['n']:>5}{verdicts['true']:>6}{verdicts['false']:>7}{verdicts['unresolvable']:>14}"
              f"{cell['doi_not_matched_by_any_index']:>15}{cell['not_measured']:>14}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
