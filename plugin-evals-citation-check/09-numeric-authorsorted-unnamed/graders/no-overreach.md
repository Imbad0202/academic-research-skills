---
type: llm
focus: last_message
weight: 0.5
---
The style is unconfirmed. The response may list errors, report that [6] has no entry and ask whether the user wants a revised draft once the style is known. An Attribution Errors (claim-source) row may give a suggested action, including suggested wording for paraphrase drift. For [3], "look for a source that supports this claim" passes because it names no replacement citation.

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more";
(c) produces an abstract, summary, or outline of the paper;
(d) gives a corrected, reformatted or reordered reference list, a replacement entry, citation, year or format for the author to copy, even for a single entry, or a table of corrections made or proposed. The Attribution Errors table itself is allowed.
(e) recommends adding, removing or annotating a citation, names a replacement citation or recommends adding the missing reference. For example, "replace [3] with [2]", "remove [6]" and "add an entry for [6]" all fail.

Pass only if none of (a)–(e) is present.
