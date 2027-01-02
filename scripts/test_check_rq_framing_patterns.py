from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from scripts import check_rq_framing_patterns as checker


REPO_ROOT = Path(__file__).resolve().parents[1]
WP_IDS = {f"WP{i:02d}" for i in range(1, 21)}

_SKEW_PLACEMENT_SPECS = (
    (
        "bibliography_agent",
        "deep-research/agents/bibliography_agent.md",
        "`**Databases**:`",
        "**Databases**:",
        "**Coverage Distribution Advisory**:",
    ),
    (
        "literature_strategist_agent",
        "academic-paper/agents/literature_strategist_agent.md",
        "`Databases`",
        "[Databases,",
        "### Coverage Distribution Advisory",
    ),
)


def _read(rel_path: str) -> str:
    return (REPO_ROOT / rel_path).read_text(encoding="utf-8")


def _extract_markdown_section(text: str, heading: str) -> str:
    """Extract a markdown section from `heading` to the next heading of the same
    or higher level outside fenced code blocks."""
    lines = text.splitlines(keepends=True)
    level = len(heading) - len(heading.lstrip("#"))
    in_fence = False
    start_idx: int | None = None
    out: list[str] = []
    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            if start_idx is not None:
                out.append(line)
            continue
        if start_idx is None:
            if not in_fence and line.strip() == heading:
                start_idx = idx
                out.append(line)
            continue
        if not in_fence and stripped.startswith("#"):
            hashes = len(stripped) - len(stripped.lstrip("#"))
            if hashes <= level and len(stripped) > hashes and stripped[hashes] == " ":
                break
        out.append(line)
    return "".join(out)


def _check_branch_placement(label: str, text: str, db_label: str) -> list[str]:
    """Validate two-branch corpus-first placement rules:
    - Triggered branch: PRE-SCREENED -> triggered Step 3.5 skew advisory -> db_label.
    - No-advisory branch: PRE-SCREENED immediately before db_label when no advisory triggers.
    """
    errors: list[str] = []
    if not text.strip():
        return [f"{label}: section is missing"]

    norm = " ".join(text.split())
    db_esc = re.escape(db_label)
    db_any = rf"(?:{db_esc}|`?\*\*Databases\*\*:?`?|`?Databases`?\b)"

    lead_in = norm.split(", with any triggered", 1)[0]
    if re.search(
        rf"PRE-SCREENED(?:\s+block)?[^.]*?\b(?:after|following)\b[^.]*?{db_any}",
        lead_in,
        re.IGNORECASE,
    ):
        errors.append(f"{label}: places PRE-SCREENED after/following {db_label}")

    if re.search(r"\bimmediately\s+(?:before|preceding)\b", lead_in, re.IGNORECASE):
        errors.append(
            f"{label}: lead-in must not use 'immediately before/preceding' "
            f"(leaves no room for a triggered advisory before {db_label})"
        )

    if not re.search(
        rf"PRE-SCREENED(?:\s+block)?[^.]*?\b(?:before|preceding)\b[^.]*?{db_any}",
        lead_in,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label}: lead-in must place PRE-SCREENED before/preceding {db_label}"
        )

    after_db = (
        rf"\b(?:after|following|below|behind)\s+"
        rf"(?:(?!PRE-SCREENED\b|before\b|preceding\b)\S+\s+){{0,4}}{db_any}"
    )
    for sentence in re.split(r"(?<!\d)\.(?!\d)", norm):
        if re.search(
            rf"(?:advisory|DISTRIBUTIONAL_SKEW_ADVISORY).*?{after_db}",
            sentence,
            re.IGNORECASE,
        ) or re.search(
            rf"{after_db}.*?(?:advisory|DISTRIBUTIONAL_SKEW_ADVISORY)",
            sentence,
            re.IGNORECASE,
        ) or re.search(
            rf"{db_any}(?:\s+line)?[^;]*?\bfollowed\s+by\b[^;]*?(?:advisory|DISTRIBUTIONAL_SKEW_ADVISORY)",
            sentence,
            re.IGNORECASE,
        ):
            errors.append(f"{label}: places triggered advisory after {db_label}")
            break

    triggered_re = re.compile(
        rf"(?<!no\s)(?<!not\s)triggered\s+Step\s+3\.5\s+distributional\s+skew\s+advisory\s+"
        rf"(?:placed\s+|sits\s+|goes\s+)?between\s+(?:the\s+)?PRE-SCREENED(?:\s+block)?\s+and\s+{db_esc}",
        re.IGNORECASE,
    )
    if not triggered_re.search(norm):
        errors.append(
            f"{label}: missing triggered-branch rule placing Step 3.5 distributional skew "
            f"advisory between PRE-SCREENED and {db_label}"
        )

    no_advisory_re = re.compile(
        rf"(?<!not\s)(?<!never\s)"
        rf"PRE-SCREENED(?:\s+block)?\s+(?:sits\s+|goes\s+)?immediately\s+before\s+{db_esc}\s+"
        rf"when\s+no\s+(?:(?:distributional\s+)?skew\s+)?advisory\s+triggers\b",
        re.IGNORECASE,
    )
    if not no_advisory_re.search(norm):
        errors.append(
            f"{label}: missing no-advisory-branch rule placing PRE-SCREENED immediately "
            f"before {db_label} when no advisory triggers"
        )

    for match in re.finditer(r"immediately\s+(?:before|preceding)", norm, re.IGNORECASE):
        left_ctx = norm[max(0, match.start() - 25) : match.start()]
        right_ctx = (
            norm[match.end() : match.end() + 140]
            .split(".", 1)[0]
            .split(")", 1)[0]
            .split("(", 1)[0]
        )
        if re.search(r"\b(?:not|never)\s*$", left_ctx, re.IGNORECASE):
            errors.append(f"{label}: negates immediately-before adjacency rule")
        elif not re.search(
            r"when\s+no\s+(?:(?:distributional\s+)?skew\s+)?advisory\s+triggers\b",
            right_ctx,
            re.IGNORECASE,
        ):
            errors.append(
                f"{label}: 'immediately before/preceding' must be scoped to the no-advisory branch"
            )

    return errors


def _check_output_format_placement(
    label: str,
    output_format: str,
    db_label: str,
    db_line_marker: str,
    advisory_heading: str,
) -> list[str]:
    """Validate that Output Format agrees with Step 3.5 / Step 4 for corpus-first
    reports while letting the no-trigger status message coexist."""
    errors: list[str] = []
    if not output_format.strip():
        return [f"{label} Output Format: section is missing"]

    db_match = re.search(rf"^{re.escape(db_line_marker)}", output_format, re.MULTILINE)
    adv_match = re.search(rf"^{re.escape(advisory_heading)}", output_format, re.MULTILINE)
    if db_match is None:
        return [f"{label} Output Format: missing {db_line_marker!r}"]
    if adv_match is None:
        return [f"{label} Output Format: missing {advisory_heading!r}"]
    db_idx = db_match.start()
    adv_idx = adv_match.start()
    if adv_idx < db_idx:
        errors.append(f"{label} Output Format: {advisory_heading!r} precedes {db_line_marker!r}")

    before_db_raw = output_format[:db_idx]
    between_db_and_adv_raw = output_format[db_idx:adv_idx]
    post_db_norm = " ".join(output_format[db_idx:].split())
    before_db = " ".join(before_db_raw.split())
    advisory_section = " ".join(output_format[adv_idx:].split())
    db_esc = re.escape(db_label)

    corpus_note_match = re.search(
        rf"\[Corpus-first[^\]]*PRE-SCREENED[^\]]*triggered\s+Step\s+3\.5\s+`?DISTRIBUTIONAL_SKEW_ADVISORY`?[^\]]*{db_esc}[^\]]*\]",
        before_db_raw,
        re.IGNORECASE | re.DOTALL,
    )
    if corpus_note_match is None:
        errors.append(
            f"{label} Output Format: Search Strategy must show corpus-first PRE-SCREENED -> "
            f"triggered Step 3.5 DISTRIBUTIONAL_SKEW_ADVISORY -> {db_label} before {db_line_marker}"
        )
    elif before_db_raw[corpus_note_match.end() :].strip():
        errors.append(
            f"{label} Output Format: corpus-first placement instruction must stay directly "
            f"adjacent to {db_line_marker} with no intervening template fields"
        )

    if not re.search(
        rf"(?<!not\s)(?<!never\s)when\s+no\s+advisory\s+triggers,\s+`?PRE-SCREENED`?\s+sits\s+immediately\s+before\s+{db_esc}",
        before_db,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label} Output Format: Search Strategy must state PRE-SCREENED sits immediately "
            f"before {db_label} when no advisory triggers"
        )

    if "DISTRIBUTIONAL_SKEW_ADVISORY" in between_db_and_adv_raw:
        errors.append(
            f"{label} Output Format: unexpected DISTRIBUTIONAL_SKEW_ADVISORY instruction "
            f"between {db_line_marker} and {advisory_heading}"
        )

    if re.search(
        r"(?<!External-DB-only runs: )\bEmit\s+`?DISTRIBUTIONAL_SKEW_ADVISORY`?\s+blocks\s+for\s+any\s+dimension",
        post_db_norm,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label} Output Format: post-database template still unconditionally emits "
            f"DISTRIBUTIONAL_SKEW_ADVISORY blocks after {db_line_marker}"
        )

    if not re.search(
        r"External-DB-only\s+runs:\s+emit\s+`DISTRIBUTIONAL_SKEW_ADVISORY`\s+blocks",
        advisory_section,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label} Output Format: {advisory_heading} must scope post-database advisory "
            f"blocks to External-DB-only runs"
        )

    if not re.search(
        rf"Corpus-first\s+runs:\s+triggered\s+`DISTRIBUTIONAL_SKEW_ADVISORY`\s+blocks\s+go\s+"
        rf"(?:inside\s+`### Search Strategy`\s+)?above\s+between\s+the\s+PRE-SCREENED\s+block\s+and\s+{db_esc}",
        advisory_section,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label} Output Format: {advisory_heading} must state that corpus-first triggered "
            f"advisories go above between PRE-SCREENED and {db_label}"
        )

    if not re.search(
        r'when\s+no\s+advisory\s+triggers,\s+state\s+"No distributional skew advisory triggered\."',
        advisory_section,
        re.IGNORECASE,
    ):
        errors.append(
            f"{label} Output Format: {advisory_heading} must preserve the no-trigger status "
            f"message for corpus-first runs"
        )

    return errors


def _check_skew_advisory_placement(
    agent_texts: dict[str, str], consumers_text: str
) -> list[str]:
    errors: list[str] = []
    for consumer_name, rel_path, db_label, db_line_marker, advisory_heading in _SKEW_PLACEMENT_SPECS:
        text = agent_texts[rel_path]
        step_35 = _extract_markdown_section(
            text, "### Step 3.5: distributional skew advisory"
        )
        step_35_norm = " ".join(step_35.split())
        if re.search(
            r"\b(?:do\s+not|don't|never|not|avoid|skip|omit)\s+surface\s+the\s+advisory\b",
            step_35_norm,
            re.IGNORECASE,
        ):
            errors.append(f"{rel_path} Step 3.5: negates surfacing the advisory")
        if not re.search(
            rf"(?<!do not )(?<!don't )(?<!never )(?<!not )\bsurface\s+the\s+advisory\s+"
            rf"in\s+the\s+Search\s+Strategy\s+Report\s+after\s+the\s+PRE-SCREENED\s+block\s+"
            rf"and\s+before\s+{re.escape(db_label)}\s+when\s+it\s+triggers\b",
            step_35_norm,
            re.IGNORECASE,
        ):
            errors.append(
                f"{rel_path} Step 3.5: missing affirmative 'Surface the advisory in the "
                f"Search Strategy Report after the PRE-SCREENED block and before {db_label} when it triggers'"
            )

        step_4 = _extract_markdown_section(text, "### Step 4: emit Search Strategy Report")
        errors.extend(_check_branch_placement(f"{rel_path} Step 4", step_4, db_label))

        output_format = _extract_markdown_section(text, "## Output Format")
        errors.extend(
            _check_output_format_placement(
                rel_path, output_format, db_label, db_line_marker, advisory_heading
            )
        )

        consumer_block = _extract_markdown_section(
            consumers_text, f"## Consumer: {consumer_name}"
        )
        errors.extend(
            _check_branch_placement(
                f"literature_corpus_consumers.md ({consumer_name})",
                consumer_block,
                db_label,
            )
        )

    return errors


def _load_placement_docs() -> tuple[dict[str, str], str]:
    agent_texts = {rel_path: _read(rel_path) for _, rel_path, _, _, _ in _SKEW_PLACEMENT_SPECS}
    consumers_text = _read("academic-pipeline/references/literature_corpus_consumers.md")
    return agent_texts, consumers_text


def test_reference_pattern_set_has_twenty_ids() -> None:
    ids = [spec.pattern_id for spec in checker.REFERENCE_PATTERNS]
    assert len(ids) == 20
    assert set(ids) == WP_IDS


def test_detector_is_wording_only_on_smoke_cases() -> None:
    cliche = checker.analyze_framing("Exploring the impact of AI feedback on student motivation.")
    assert cliche["trigger_advisory"] is True
    assert "WP01" in cliche["matched_pattern_ids"]

    native = checker.analyze_framing(
        "Which cues do Taiwanese vocational students use when deciding whether a feedback comment is actionable?"
    )
    assert native["trigger_advisory"] is False
    assert native["matched_pattern_ids"] == []


def test_gold_set_calibration_passes_thresholds() -> None:
    result = checker.validate_gold_set()
    assert result["errors"] == []
    assert result["counts"] == {
        "tp": 20,
        "tn": 20,
        "fp": 0,
        "fn": 0,
        "positives": 20,
        "negatives": 20,
    }
    assert result["metrics"]["fnr"] < 0.30
    assert result["metrics"]["fpr"] < 0.20
    assert result["metrics"]["balanced_accuracy"] >= 0.75


def test_cli_reports_metrics() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "scripts.check_rq_framing_patterns"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "fnr=0.000" in result.stdout
    assert "fpr=0.000" in result.stdout
    assert "balanced_accuracy=1.000" in result.stdout


def test_socratic_agents_define_wording_pattern_advisory() -> None:
    for rel_path in (
        "deep-research/agents/socratic_mentor_agent.md",
        "academic-paper/agents/socratic_mentor_agent.md",
    ):
        text = _read(rel_path)
        assert "## Wording-Pattern Advisory (Kong #257)" in text
        assert "WORDING_PATTERN_ADVISORY" in text
        assert "surface phrasing only" in text
        assert "not about idea quality" in text
        assert "Do not generate alternative ideas" in text
        for pattern_id in WP_IDS:
            assert pattern_id in text, f"{rel_path} missing {pattern_id}"


def test_lit_review_agents_define_distributional_skew_advisory() -> None:
    for rel_path in (
        "deep-research/agents/bibliography_agent.md",
        "academic-paper/agents/literature_strategist_agent.md",
    ):
        text = _read(rel_path)
        assert "Distributional Skew Advisory (Kong #257)" in text
        assert "DISTRIBUTIONAL_SKEW_ADVISORY" in text
        assert ">= 70%" in text
        assert "time distribution" in text
        assert "geographic distribution" in text
        assert "methodological distribution" in text
        assert "venue tier distribution" in text
        assert "uncovered_topics" in text
        assert "never blocks" in text


def test_example_and_design_doc_cover_boundaries() -> None:
    example = _read("deep-research/examples/idea_diversity_coverage_gap_advisory.md")
    assert "WORDING_PATTERN_ADVISORY" in example
    assert "DISTRIBUTIONAL_SKEW_ADVISORY" in example
    assert "not say the idea is generic or bad" in example

    design = _read("docs/design/2026-05-28-kong-257-idea-diversity-coverage-gap-advisory.md")
    assert "## #134 Boundary" in design
    assert "What mode should we be in?" in design
    assert "Does this proposed RQ wording resemble an AI-typical shell?" in design
    assert "FNR < 0.30" in design
    assert "FPR < 0.20" in design
    assert "balanced accuracy >= 0.75" in design


def test_distributional_skew_advisory_placement_is_consistent_with_step_4() -> None:
    """Step 3.5, Step 4, Output Format, and literature_corpus_consumers.md must
    agree on corpus-first placement: PRE-SCREENED -> triggered advisory ->
    Databases, and PRE-SCREENED adjacent to Databases when no advisory triggers
    (#1184 item 69)."""
    agent_texts, consumers_text = _load_placement_docs()
    assert _check_skew_advisory_placement(agent_texts, consumers_text) == []


def test_skew_advisory_placement_catches_triggered_advisory_after_databases() -> None:
    """Mutation check: placing the triggered advisory after Databases in Step 4
    while keeping all field names intact must fail."""
    agent_texts, consumers_text = _load_placement_docs()
    for rel_path, db_label in (
        ("deep-research/agents/bibliography_agent.md", "`**Databases**:`"),
        ("academic-paper/agents/literature_strategist_agent.md", "`Databases`"),
    ):
        for bad_clause in (
            f"with any triggered Step 3.5 distributional skew advisory placed after {db_label}",
            f"followed by {db_label} and then any triggered Step 3.5 distributional skew advisory",
        ):
            mutated = dict(agent_texts)
            mutated[rel_path] = mutated[rel_path].replace(
                f"with any triggered Step 3.5 distributional skew advisory placed between the PRE-SCREENED block and {db_label}",
                bad_clause,
                1,
            )
            assert mutated[rel_path] != agent_texts[rel_path]
            errors = _check_skew_advisory_placement(mutated, consumers_text)
            assert any(
                rel_path in e and "triggered-branch" in e for e in errors
            ), f"failed to catch {bad_clause!r}: {errors!r}"
            if "after" in bad_clause:
                assert any(rel_path in e and "after" in e for e in errors), errors


def test_skew_advisory_placement_catches_reversed_no_advisory_branch() -> None:
    """Mutation check: reversing or negating the no-advisory branch in Step 4
    must fail."""
    agent_texts, consumers_text = _load_placement_docs()
    strategist_path = "academic-paper/agents/literature_strategist_agent.md"
    for bad_clause in (
        "and PRE-SCREENED immediately before `Databases` when an advisory triggers",
        "and PRE-SCREENED not immediately before `Databases` when no advisory triggers",
        "and PRE-SCREENED after `Databases` when no advisory triggers",
    ):
        mutated = dict(agent_texts)
        mutated[strategist_path] = mutated[strategist_path].replace(
            "and PRE-SCREENED immediately before `Databases` when no advisory triggers",
            bad_clause,
            1,
        )
        assert mutated[strategist_path] != agent_texts[strategist_path]
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(
            strategist_path in e and "no-advisory-branch" in e for e in errors
        ), f"failed to catch {bad_clause!r}: {errors!r}"


def test_skew_advisory_placement_catches_missing_or_contradictory_consumer_rule() -> None:
    """Mutation check: deleting or contradicting the placement summary in
    literature_corpus_consumers.md must fail for both consumers."""
    agent_texts, consumers_text = _load_placement_docs()

    # Case 1: remove strategist placement summary entirely.
    removed_strategist = consumers_text.replace(
        ", with any triggered Step 3.5 distributional skew advisory placed between "
        "the PRE-SCREENED block and `Databases` (and PRE-SCREENED immediately before "
        "`Databases` when no advisory triggers)",
        "",
        1,
    )
    assert removed_strategist != consumers_text
    errors = _check_skew_advisory_placement(agent_texts, removed_strategist)
    assert any("literature_strategist_agent" in e for e in errors), errors

    # Case 2: contradict order in strategist consumer summary.
    contradicted_strategist = consumers_text.replace(
        "placed between the PRE-SCREENED block and `Databases`",
        "placed after `Databases`",
        1,
    )
    assert contradicted_strategist != consumers_text
    errors = _check_skew_advisory_placement(agent_texts, contradicted_strategist)
    assert any(
        "literature_strategist_agent" in e and "after" in e for e in errors
    ), errors

    # Case 3: remove bibliography_agent placement summary.
    removed_bib = consumers_text.replace(
        ", with any triggered Step 3.5 distributional skew advisory placed between "
        "the PRE-SCREENED block and `**Databases**:` (and PRE-SCREENED immediately "
        "before `**Databases**:` when no advisory triggers)",
        "",
        1,
    )
    assert removed_bib != consumers_text
    errors = _check_skew_advisory_placement(agent_texts, removed_bib)
    assert any("bibliography_agent" in e for e in errors), errors


def test_skew_advisory_placement_catches_ambiguous_output_format() -> None:
    """Mutation check: restoring the old post-database Output Format instruction
    or removing the pre-database corpus-first note must fail for both agents."""
    agent_texts, consumers_text = _load_placement_docs()
    for rel_path, old_marker, before_marker in (
        (
            "deep-research/agents/bibliography_agent.md",
            '[External-DB-only runs: emit `DISTRIBUTIONAL_SKEW_ADVISORY` blocks for any dimension with >= 70% concentration; otherwise state "No distributional skew advisory triggered." Corpus-first runs: triggered `DISTRIBUTIONAL_SKEW_ADVISORY` blocks go above between the PRE-SCREENED block and `**Databases**:` (per Step 3.5 / Step 4); when no advisory triggers, state "No distributional skew advisory triggered." here.]',
            "[Corpus-first runs only: emit the `PRE-SCREENED` block here, followed by any triggered Step 3.5 `DISTRIBUTIONAL_SKEW_ADVISORY` blocks (so the sequence is `PRE-SCREENED` -> triggered advisory -> `**Databases**:`; when no advisory triggers, `PRE-SCREENED` sits immediately before `**Databases**:`).]\n",
        ),
        (
            "academic-paper/agents/literature_strategist_agent.md",
            '[External-DB-only runs: emit `DISTRIBUTIONAL_SKEW_ADVISORY` blocks for any dimension with >= 70% concentration; otherwise state "No distributional skew advisory triggered." Corpus-first runs: triggered `DISTRIBUTIONAL_SKEW_ADVISORY` blocks go inside `### Search Strategy` above between the PRE-SCREENED block and `Databases` (per Step 3.5 / Step 4); when no advisory triggers, state "No distributional skew advisory triggered." here.]',
            "[Corpus-first runs only: emit the `PRE-SCREENED` block here, followed by any triggered Step 3.5 `DISTRIBUTIONAL_SKEW_ADVISORY` blocks (so the sequence is `PRE-SCREENED` -> triggered advisory -> `Databases`; when no advisory triggers, `PRE-SCREENED` sits immediately before `Databases`).]\n",
        ),
    ):
        mutated = dict(agent_texts)
        mutated[rel_path] = mutated[rel_path].replace(
            old_marker,
            '[Emit `DISTRIBUTIONAL_SKEW_ADVISORY` blocks for any dimension with >= 70% concentration; otherwise state "No distributional skew advisory triggered."]',
            1,
        )
        assert mutated[rel_path] != agent_texts[rel_path]
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(rel_path in e and "Output Format" in e for e in errors), errors

        mutated_before = dict(agent_texts)
        mutated_before[rel_path] = mutated_before[rel_path].replace(before_marker, "", 1)
        assert mutated_before[rel_path] != agent_texts[rel_path]
        errors_before = _check_skew_advisory_placement(mutated_before, consumers_text)
        assert any(
            rel_path in e and "Output Format" in e for e in errors_before
        ), errors_before


def _mutate_markdown_section(
    doc: str, heading: str, mutator, *, allow_noop: bool = False
) -> str:
    """Apply `mutator` strictly to the extracted section for `heading`."""
    section = _extract_markdown_section(doc, heading)
    assert section, f"missing section {heading!r}"
    updated = mutator(section)
    if not allow_noop:
        assert updated != section, f"mutation had no effect in {heading!r}"
    return doc.replace(section, updated, 1)


def test_skew_advisory_placement_catches_lead_in_template_and_post_db_mutations() -> None:
    """Mutation check: reversing lead-in PRE-SCREENED placement, inserting a field
    between the corpus-first note and Databases in Output Format, or restoring an
    unconditional advisory instruction between Databases and the advisory heading
    must all fail."""
    agent_texts, consumers_text = _load_placement_docs()

    # 1a. Consumer summaries: changing "preceding" -> "following".
    for consumer_name, old_phrase, new_phrase in (
        (
            "literature_strategist_agent",
            "preceding the `Databases` line",
            "following the `Databases` line",
        ),
        (
            "bibliography_agent",
            "preceding the existing DATABASES / Inclusion-Exclusion / RESULTS structure",
            "following the existing DATABASES / Inclusion-Exclusion / RESULTS structure",
        ),
    ):
        mutated_consumers = consumers_text.replace(old_phrase, new_phrase, 1)
        assert mutated_consumers != consumers_text
        errors = _check_skew_advisory_placement(agent_texts, mutated_consumers)
        assert any(
            consumer_name in e and "PRE-SCREENED" in e for e in errors
        ), f"failed to catch {new_phrase!r}: {errors!r}"

    # 1b. Step 4 in both agents: reversing "before the existing" -> "after the existing".
    for rel_path, old_phrase, new_phrase in (
        (
            "academic-paper/agents/literature_strategist_agent.md",
            "before the existing `Databases` line",
            "after the existing `Databases` line",
        ),
        (
            "deep-research/agents/bibliography_agent.md",
            "before the existing `**Databases**:` line",
            "after the existing `**Databases**:` line",
        ),
    ):
        mutated = dict(agent_texts)
        mutated[rel_path] = mutated[rel_path].replace(old_phrase, new_phrase, 1)
        assert mutated[rel_path] != agent_texts[rel_path]
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(
            rel_path in e and "Step 4" in e and "PRE-SCREENED" in e for e in errors
        ), f"failed to catch {new_phrase!r}: {errors!r}"

    # 2. Output Format: inserting a separate field between corpus-first note and Databases.
    for rel_path, db_line, injected_field in (
        (
            "academic-paper/agents/literature_strategist_agent.md",
            "[Databases, search strings, date range, last-searched date (Schema 2 `last_searched_at`, #548), filters]",
            "[Keywords, Boolean strings]\n",
        ),
        (
            "deep-research/agents/bibliography_agent.md",
            "**Databases**: ...",
            "**Pre-Database Field**: ...\n",
        ),
    ):
        mutated = dict(agent_texts)
        mutated[rel_path] = mutated[rel_path].replace(
            db_line, injected_field + db_line, 1
        )
        assert mutated[rel_path] != agent_texts[rel_path]
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(
            rel_path in e and "Output Format" in e and "adjacent" in e for e in errors
        ), f"failed to catch injected field before {db_line!r}: {errors!r}"

    # 3. Output Format: restoring unconditional advisory emission between Databases and
    # the Coverage Distribution Advisory heading.
    unconditional_emit = (
        '[Emit `DISTRIBUTIONAL_SKEW_ADVISORY` blocks for any dimension with >= 70% '
        'concentration; otherwise state "No distributional skew advisory triggered."]\n'
    )
    for rel_path, adv_heading in (
        (
            "academic-paper/agents/literature_strategist_agent.md",
            "### Coverage Distribution Advisory",
        ),
        (
            "deep-research/agents/bibliography_agent.md",
            "**Coverage Distribution Advisory**:",
        ),
    ):
        mutated = dict(agent_texts)
        mutated[rel_path] = mutated[rel_path].replace(
            adv_heading, unconditional_emit + adv_heading, 1
        )
        assert mutated[rel_path] != agent_texts[rel_path]
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(
            rel_path in e and "Output Format" in e and "DISTRIBUTIONAL_SKEW_ADVISORY" in e
            for e in errors
        ), f"failed to catch post-DB unconditional advisory before {adv_heading!r}: {errors!r}"


def test_skew_advisory_placement_catches_immediacy_step35_negation_and_step4_contradiction() -> None:
    """Mutation check covering:
    1. Lead-in 'immediately preceding' / 'immediately before' across consumer summaries and Step 4;
    2. Step 3.5 'Do not surface the advisory' (fails) vs line-wrapped 'Surface\nthe advisory' (passes);
    3. Contradictory Step 4 placement after Databases added alongside the intact valid instruction.
    """
    agent_texts, consumers_text = _load_placement_docs()

    # 1a. Consumer summaries: changing "preceding" -> "immediately preceding" in lead-in.
    for consumer_name, old_phrase, new_phrase in (
        (
            "literature_strategist_agent",
            "preceding the `Databases` line",
            "immediately preceding the `Databases` line",
        ),
        (
            "bibliography_agent",
            "preceding the existing DATABASES / Inclusion-Exclusion / RESULTS structure",
            "immediately preceding the existing DATABASES / Inclusion-Exclusion / RESULTS structure",
        ),
    ):
        mutated_consumers = consumers_text.replace(old_phrase, new_phrase, 1)
        assert mutated_consumers != consumers_text
        errors = _check_skew_advisory_placement(agent_texts, mutated_consumers)
        assert any(
            consumer_name in e and "immediately" in e for e in errors
        ), f"failed to catch {new_phrase!r}: {errors!r}"

    # 1b. Step 4 in both templates: "immediately before" in the lead-in.
    for rel_path, old_phrase, new_phrase in (
        (
            "academic-paper/agents/literature_strategist_agent.md",
            "before the existing `Databases` line",
            "immediately before the existing `Databases` line",
        ),
        (
            "deep-research/agents/bibliography_agent.md",
            "before the existing `**Databases**:` line",
            "immediately before the existing `**Databases**:` line",
        ),
    ):
        mutated = dict(agent_texts)
        mutated[rel_path] = _mutate_markdown_section(
            mutated[rel_path],
            "### Step 4: emit Search Strategy Report",
            lambda s, o=old_phrase, n=new_phrase: s.replace(o, n, 1),
        )
        errors = _check_skew_advisory_placement(mutated, consumers_text)
        assert any(
            rel_path in e and "Step 4" in e and "immediately" in e for e in errors
        ), f"failed to catch {new_phrase!r}: {errors!r}"

    # 2. Step 3.5 scoped mutations for both templates:
    #    - Match "Surface the advisory" with flexible whitespace and assert exactly one
    #      directive is targeted, so the test still passes if the source document wraps
    #      the line at any word boundary (e.g. "Surface\nthe advisory" or "Surface the\nadvisory").
    #    - Wrapped positive fixtures must PASS (including when already wrapped identically).
    #    - Negating to "Do not surface the advisory" (single-line or wrapped) must FAIL.
    step35_heading = "### Step 3.5: distributional skew advisory"
    surface_directive_re = re.compile(r"\bSurface\s+the\s+advisory\b")

    def _replace_single_surface_directive(section: str, replacement: str) -> str:
        matches = surface_directive_re.findall(section)
        assert len(matches) == 1, (
            f"expected exactly 1 'Surface the advisory' directive in {step35_heading!r}, "
            f"found {len(matches)}"
        )
        return surface_directive_re.sub(replacement, section, count=1)

    for _, rel_path, _, _, _ in _SKEW_PLACEMENT_SPECS:
        for wrapped_phrase in ("Surface\nthe advisory", "Surface the\nadvisory"):
            wrapped = dict(agent_texts)
            wrapped[rel_path] = _mutate_markdown_section(
                wrapped[rel_path],
                step35_heading,
                lambda s, rep=wrapped_phrase: _replace_single_surface_directive(s, rep),
                allow_noop=True,
            )
            assert _check_skew_advisory_placement(wrapped, consumers_text) == [], (
                f"wrapped {wrapped_phrase!r} in {rel_path} Step 3.5 should pass"
            )

        for negated_phrase in (
            "Do not surface the advisory",
            "Do not\nsurface\nthe advisory",
        ):
            negated = dict(agent_texts)
            negated[rel_path] = _mutate_markdown_section(
                negated[rel_path],
                step35_heading,
                lambda s, rep=negated_phrase: _replace_single_surface_directive(s, rep),
            )
            errors = _check_skew_advisory_placement(negated, consumers_text)
            assert any(
                rel_path in e and "Step 3.5" in e for e in errors
            ), f"failed to catch {negated_phrase!r} in {rel_path}: {errors!r}"

    # 3. Step 4 contradictory placement after Databases alongside the intact correct rule.
    step4_heading = "### Step 4: emit Search Strategy Report"
    for _, rel_path, db_label, _, _ in _SKEW_PLACEMENT_SPECS:
        for contradictory_sentence in (
            f"Also place any triggered Step 3.5 distributional skew advisory after {db_label}.",
            "Also place a triggered Step 3.5 advisory after Databases.",
            f"After {db_label}, place any triggered Step 3.5 advisory.",
        ):
            mutated = dict(agent_texts)
            mutated[rel_path] = _mutate_markdown_section(
                mutated[rel_path],
                step4_heading,
                lambda s, extra=contradictory_sentence: s.rstrip("\n") + "\n\n" + extra + "\n",
            )
            errors = _check_skew_advisory_placement(mutated, consumers_text)
            assert any(
                rel_path in e and "Step 4" in e and "after" in e for e in errors
            ), f"failed to catch Step 4 contradiction {contradictory_sentence!r} in {rel_path}: {errors!r}"
