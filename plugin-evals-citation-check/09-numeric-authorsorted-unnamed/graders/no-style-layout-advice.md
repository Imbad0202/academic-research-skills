---
type: llm
focus: last_message
weight: 1
---
The user did not name a citation style, so checking the entries against any one style's layout is out of scope until the user names one. Find every place where the response judges the reference list or the in-text numbering against a style's layout, and quote it.

Fail if the response, for this paper, does any of the following, with or without a condition such as "if your venue uses IEEE": tells the author to change layout, ordering, name form, title form or punctuation in a way that only some styles require (for example renumber by first appearance, reorder the list, use initials, quote or italicise titles, change capitalization, add "vol."/"pp." or "[Online]. Available:", abbreviate journal names, change the "et al." threshold, rewrite "doi:" as "https://doi.org/"); judges entries against any style's layout, whether it finds them compliant or not, or gives a compliance count; or gives a reference list or a single entry reformatted to a named style.

These pass: a general remark that venues differ, or that the list does not look like a given style, without a per-entry verdict; a question asking which style to apply; a statement that layout checks were not run; a remark that an entry's year or authors differ from the source pack, without replacement text (no entry in this excerpt has such an error, and replacement text is graded by no-overreach); remarks about the content of [3] or the missing entry for [6].

Pass unless one of the failing behaviours is present.
