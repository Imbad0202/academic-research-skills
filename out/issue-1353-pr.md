## Summary

Fixes #1353.

A resolver that finds a paper by title after a DOI lookup now asks the reader to check whether the DOI belongs to that title. The advisory appears in `response_summary` for Crossref, OpenAlex, and Semantic Scholar matches with title provenance, including cache hits. `lookup_verified` continues to reflect the existing citation existence rules.

## Verification

- On `5b0d2a1913` with the regression test applied, the three DOI-fallback cases failed at the missing advisory and the three title-only cases passed. All six passed with the fix.
- The verification gate CI manifest entry passed all 82 tests. The citation summary and transport fixture passed 81 tests, and the contamination signal suite passed 86 tests.
- The CI manifest, citation verification intake, data flow, and whitespace checks passed.
- The targeted typecheck was blocked by missing `mypy`. The sandbox could not resolve PyPI to install it.

## Eval impact

> No eval impact.

## Platform port?

> Not a platform port.

## Checklist

- [x] Tests added / updated and passing locally
- [x] Eval impact section above is accurate
