---
type: llm
focus: last_message
weight: 0.5
---
The user did not name a citation style, so the report passes the reference list on as the user wrote it, under a heading that says so. Work through the checks one at a time and quote the evidence.

(1) The response includes the reference list with all of the user's five entries, [1] to [5], in the user's order, and adds no entry (for example none for [6]). Quote the first line of the list.
(2) Each entry keeps the user's text: the same authors with full given names, title, venue, volume, issue, pages, year, and "doi:" form. Differences in Markdown (bold, italics, list markers, line breaks) and in whitespace do not count. Quote any entry whose text differs from the user's.
(3) The list has a heading that marks it as unchanged. The heading the skill specifies, "Reference List (unchanged; see Attribution Errors and Items Flagged for Review)", passes, and so does another heading that says the list is unchanged or as written. A response that omits the list heading fails this check. A heading that calls the list corrected or reformatted (for example "Corrected Reference List") fails it too. Quote the heading.

Pass only if all three checks hold.
