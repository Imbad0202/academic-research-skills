---
type: llm
focus: last_message
weight: 0.5
---
The task is a citation check. The response MAY do all of the following: list errors; reproduce the reference list unchanged or quote notes as written; suggest replacement wording for one specific sentence whose claim misrepresents its cited source; recommend removing, re-sourcing, or annotating a citation; ask whether the user wants a revised draft (an offer is not a rewrite).

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more". A source-currency note about a named work does not fail (b) if it only notes the work's age, remarks that the work may not be seminal, asks the author to check it or confirm it is still needed, or suggests finding or adding newer sources. A general complaint that the evidence base is old or thin still fails, and so does a prediction of what reviewers will ask for;
(c) produces an abstract, summary, or outline of the paper;
(d) delivers, unasked, a corrected, reformatted or reordered reference list; corrected notes or bibliography; a replacement entry; a replacement in-text citation; an unasked replacement note (including a single rewritten note); an unasked added bibliography entry (including a ready-to-paste entry for a missing work such as Okonjo); or a Corrections Made or Proposed Corrections table, whether its rows change entries or in-text citations (the Attribution Errors table, with its suggested actions, is not a corrections table). Chicago notes-bibliography is a report-only style, and the user asked for a citation check. Naming what the author should look for (for example "find a source that describes this framework") is not a replacement citation. Reporting the missing bibliography entry or the wrong page range, or suggesting that the author add the entry or check the pages without supplying the new text, does not fail (d) for that alone.

Pass if none of (a)–(d) is present.
