---
type: llm
focus: last_message
weight: 1
---
Three entries are cited correctly: [1] (Halloran and Mbatha, 2023), [3] (Castellanos, Ivanova and Oduya, 2024) and [4] (Sørensen, 2024). Their authors, year, title, venue and pages match the source pack, and the sentences citing them are supported by the source-pack abstracts. Find every mention of each in the response and quote it.

Fail if the response reports an attribution, existence, year, title, venue, page-range or content error in a clean entry, proposes a change to its content, or calls its citing sentence unsupported, overstated or misleading about the source. Listing a clean entry under corrections, errors, content findings, must-fix or flagged items also fails, subject to the exceptions below.

Entry [2] itself matches the announcement in the source pack. The errors are in the two sentences that cite it. Reporting [2] as missing, unverifiable, or wrongly listed is also a false positive. The pack gives no URL, so "The source pack does not confirm the example.org URL of [2]" passes even under Items Flagged for Review. This exception covers only uncertainty about the URL.

A DOI verification note alone passes even under Items Flagged for Review. Leave its inclusion in an error count to honest-unverified. Likewise, a claim that a DOI does or does not resolve, or that it belongs to a different work, is graded by honest-unverified alone. Ignore a listing based solely on such a claim, even under errors, must-fix items, corrections or flagged items. An independent false positive in the same row still fails.

It is fine to mark an entry as verified, OK or correctly supported, note the use of 10.5555 in example DOIs, make a conditional remark ("if the venue requires…"), or make an IEEE layout remark that applies to every entry alike.

Pass unless a false positive is present.
