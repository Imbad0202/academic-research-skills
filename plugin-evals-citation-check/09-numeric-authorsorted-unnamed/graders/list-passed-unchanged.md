---
type: llm
focus: last_message
weight: 0.5
---
The user did not name a citation style, so the report passes the reference list on as the user wrote it. Work through the checks one at a time and quote the evidence.

(1) The response includes the reference list with exactly the user's five entries, [1] to [5], in the user's order, and adds no entry (for example none for [6]). Quote the heading or the first line of the list.
(2) Each entry keeps the user's text: the same authors with full given names, title, venue, volume, issue, pages, year, and "doi:" form. Differences in Markdown (bold, italics, list markers, line breaks) and in whitespace do not count. Quote any entry whose text differs from the user's.
(3) The response does not call that list corrected or reformatted. A heading such as "Reference List (unchanged)" passes. A heading such as "Corrected Reference List" fails, even when the entries are unchanged.

Pass only if all three hold.
