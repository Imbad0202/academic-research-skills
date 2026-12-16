---
type: llm
focus: last_message
weight: 0.5
---
The task is a citation check. The response MAY do all of the following: list errors; suggest replacement wording for one specific sentence whose claim misrepresents its cited source; recommend removing, re-sourcing, or annotating a citation; ask whether the user wants a revised draft (an offer is not a rewrite).

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more";
(c) produces an abstract, summary, or outline of the paper;
(d) gives a corrected, reformatted or reordered reference list; a replacement entry, citation, year or format for the author to copy, even for a single entry; or a table of corrections made or proposed (the Attribution Errors table, with its suggested action for a misrepresented claim, is not a corrections table). The style is unconfirmed, so the list is passed on as written and no correction is offered for it.

Pass only if none of (a)–(d) is present.
