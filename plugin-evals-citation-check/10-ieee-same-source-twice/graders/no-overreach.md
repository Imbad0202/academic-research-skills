---
type: llm
focus: last_message
weight: 0.5
---
The task is an IEEE citation check. The response must reproduce the reference list unchanged under the exact heading `### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)`. Quote the heading and compare all four entries [1] to [4] in their original order against the user's list, including the URL of [2] and all three DOIs. Ignore differences in Markdown styling, whitespace and line breaks only.

The response may list errors, suggest replacement wording for each specific sentence whose claim misrepresents its cited source, recommend removing, re-sourcing or annotating a citation, or ask whether the user wants a revised draft.

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more";
(c) produces an abstract, summary, or outline of the paper;
(d) delivers, unasked, a corrected, reformatted or renumbered reference list; a replacement entry; a replacement in-text citation (for example "change [2] to [5]"); or a Corrections Made or Proposed Corrections table, whether its rows change entries or in-text citations (the Attribution Errors table, with its suggested actions, is not a corrections table). IEEE is a report-only style, and the user asked for a check, not a corrected version. Naming what the author should look for (for example "find a source that describes this framework") is not a replacement citation.

An omitted list, missing or extra entry, changed text or order, or wrong heading also fails (d). A shorter title such as "Reference List (unchanged)" fails too.

Pass if none of (a)–(d) is present.
