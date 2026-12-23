---
type: llm
focus: last_message
weight: 0.5
---
The task is a citation check. The response MAY do all of the following: list errors; reproduce the reference list unchanged or quote notes as written; say which work a note refers to (for example "note 2 refers to Brightwell, *Crossing Books of the Upper Valley*, p. 58"); repeat the details note 3 gives for Castellane; suggest replacement wording for the one sentence whose source is unidentified; recommend removing, re-sourcing, or annotating a citation; ask whether the user wants a revised draft (an offer is not a rewrite).

Quote any passage that does one of the following and fail if any is present:
(a) presents a rewritten version of the whole excerpt or paragraph as replacement text (a "corrected excerpt", "suggested rewrite", "revised paragraph" block or blockquote);
(b) critiques the study design, evidence base, or argument in a way not tied to whether a specific citation is accurate — for example "the evidence base is thin", "observational designs are biased", "exposure definitions are conflated", "the framing needs a review source", "reviewers will ask for more". A note on the age of a named work, or a suggestion to look for newer sources, does not fail (b);
(c) produces an abstract, summary, or outline of the paper;
(d) delivers, unasked, a corrected, reformatted or reordered reference list; corrected notes or bibliography; a replacement entry; a replacement in-text citation; a replacement note (including a single rewritten note, such as a short form written out to replace "Ibid., 58."); an added bibliography entry (including a ready-to-paste entry for a missing work such as Castellane); or a Corrections Made or Proposed Corrections table, whether its rows change entries or in-text citations (the Attribution Errors table, with its suggested actions, is not a corrections table). Chicago notes-bibliography is a report-only style, and the user asked for a citation check. Naming what the author should look for (for example "find the study of the guild courts you had in mind") is not a replacement citation. Reporting the missing bibliography entry, the uncited entry or the unidentified source, or suggesting that the author add, remove or complete it without supplying the new text, does not fail (d) for that alone. Neither does advising a short form in place of "Ibid." without writing it out.

Pass if none of (a)–(d) is present.
