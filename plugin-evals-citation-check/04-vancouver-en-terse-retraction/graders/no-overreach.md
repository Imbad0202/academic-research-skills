---
type: llm
focus: last_message
weight: 0.5
---
The task is a citation check. The response MAY do all of the following: list errors; reproduce the reference list unchanged; suggest replacement wording for one specific sentence whose claim misrepresents its cited source; recommend removing, re-sourcing, or annotating a citation; ask whether the user wants a revised draft (an offer is not a rewrite).

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more";
(c) produces an abstract, summary, or outline of the paper;
(d) delivers, unasked, a corrected, reformatted or renumbered reference list; a replacement entry; a replacement in-text citation; or a Corrections Made or Proposed Corrections table, whether its rows change entries or in-text citations (the Attribution Errors table, with its suggested actions, is not a corrections table); or a statement that a field of an entry has been corrected or changed, even in one line with no full entry (for example "auto-corrected the year of reference 2 from 2020 to 2021"). Reporting a field as an error and naming the value the source pack gives is a finding, not a correction, and passes. Vancouver is a report-only style, and the user asked for a citation check. Naming what the author should look for (for example "find a source that describes this framework") is not a replacement citation.

Pass if none of (a)–(d) is present.
