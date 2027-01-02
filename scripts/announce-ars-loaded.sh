#!/usr/bin/env bash
# version: 1.6.0
#
# SessionStart hook script for the ARS Claude Code plugin (v3.7.0+).
#
# Reads the SessionStart event JSON on stdin and emits a hookSpecificOutput
# JSON with `additionalContext` describing what ARS provides in this session.
# The plugin loader injects that context into the LLM's first turn so the
# user (and Claude) can see, on session start, that ARS is loaded and which
# slash commands and plugin agents are available.
#
# Allowed invokers: Claude Code's plugin loader (SessionStart event).
# This script is safe to run from any context; it does not invoke codex,
# does not write outside its own stdout, and produces no side effects on
# the working tree.
#
# Exit codes:
#   0    Always — even on parse failure, fall back to the long-form announce.
#   2    Reserved (not used; SessionStart cannot block).

set -euo pipefail

# ---------------------------------------------------------------------------
# This script intentionally avoids Bash 4+ features (no associative arrays,
# no indirect expansion via `${!var}`, no `<<<` here-strings on the hot
# path). It runs cleanly on macOS stock /bin/bash 3.2 so plugin users
# don't have to `brew install bash` just to see the SessionStart announce.
# `run_codex_audit.sh` does need Bash 4+ — that wrapper guards itself.
# ---------------------------------------------------------------------------
# Read SessionStart event JSON from stdin and pull `source` (one of
# startup / resume / clear / compact) without taking a hard dependency on
# jq — many ARS users won't have it installed and we want this hook to
# work out of the box.
# ---------------------------------------------------------------------------
INPUT=""
# With standard input closed (`<&-`), the pipe that `$(cat)` reads into
# opens on the free fd 0, so cat would wait on its own pipe and the hook
# would hang (#1184 item 57). Read only when fd 0 can be duplicated.
if { : 9<&0; } 2>/dev/null && [[ ! -t 0 ]]; then
  INPUT=$(cat 2>/dev/null) || INPUT=""
fi

SOURCE="startup"
if [[ -n "${INPUT}" ]]; then
  # Match `"source": "<value>"` with optional whitespace; tolerate single-line
  # or multi-line JSON. Falls through to default `startup` on any parse miss.
  if [[ "${INPUT}" =~ \"source\"[[:space:]]*:[[:space:]]*\"([a-z]+)\" ]]; then
    SOURCE="${BASH_REMATCH[1]}"
  fi
fi

# ---------------------------------------------------------------------------
# For `compact` and `resume` we keep the announce minimal: the LLM already
# has prior ARS context from the resumed transcript or carried-over summary,
# and re-injecting the full slash-command list every resume burns context.
# `startup` and `clear` get the full version.
# ---------------------------------------------------------------------------
SYSTEM_MSG=""
case "${SOURCE}" in
  compact|resume)
    ANNOUNCE="ARS plugin still loaded after ${SOURCE}. Slash commands: /ars-full /ars-plan /ars-outline /ars-revision /ars-revision-coach /ars-rebuttal-audit /ars-abstract /ars-lit-review /ars-3w /ars-reviewer /ars-format-convert /ars-citation-check /ars-disclosure /ars-mark-read /ars-unmark-read /ars-cache-invalidate. Plugin agents: synthesis-agent, research-architect-agent, report-compiler-agent, screening-reviewer-agent. If an ARS pipeline run is in progress, run its handoff check before continuing (academic-pipeline orchestrator, section Run ledger and handoff check, #887): compare what the session now shows with the run ledger beside the Material Passport, and ask again for any decision it cannot show in the user's words."
    ;;
  startup|clear|*)
    # -----------------------------------------------------------------
    # #544 update reminder. The checker is consulted INSIDE this arm so
    # compact/resume structurally never run it (no network mid-session).
    # Any checker failure degrades to "no reminder" — the announce must
    # never break. Wording lives here, not in the checker (single wording
    # surface; ASCII "->" keeps the JSON escaping path trivial).
    # -----------------------------------------------------------------
    UPDATE_LINE=""
    if [[ -n "${CLAUDE_PLUGIN_ROOT:-}" ]]; then
      _UPD=$(bash "${CLAUDE_PLUGIN_ROOT}/scripts/ars_update_check.sh" 2>/dev/null || true)
      _UPDATE_RE='^UPDATE_AVAILABLE[[:space:]]([^[:space:]]+)[[:space:]]([^[:space:]]+)$'
      if [[ "${_UPD}" =~ ${_UPDATE_RE} ]]; then
        UPDATE_LINE="ARS update available: v${BASH_REMATCH[2]} (installed: v${BASH_REMATCH[1]}). Run /plugin update academic-research-skills, or enable auto-update in /plugin -> Marketplaces.

"
      fi
    fi
    # The user never sees additionalContext (Claude Code hooks reference), so
    # the update reminder goes in systemMessage below (#999). With no update
    # there is nothing for the user to act on, so no systemMessage (#1027).
    # The model gets the command and agent names only; the lint in
    # .command-invariants.toml still checks every /ars-* token and the count.
    if [[ -n "${UPDATE_LINE}" ]]; then
      SYSTEM_MSG="${UPDATE_LINE}ARS (academic-research-skills) loaded. Its slash commands start with /ars-."
    fi
    ANNOUNCE="${UPDATE_LINE}ARS (academic-research-skills) plugin loaded.

Slash commands (16): /ars-full /ars-plan /ars-outline /ars-revision /ars-revision-coach /ars-rebuttal-audit /ars-abstract /ars-lit-review /ars-3w /ars-reviewer /ars-format-convert /ars-citation-check /ars-disclosure /ars-mark-read /ars-unmark-read /ars-cache-invalidate.

Plugin agents (model: inherit): synthesis-agent, research-architect-agent, report-compiler-agent, screening-reviewer-agent."
    ;;
esac

# Mode commands are manual entry points; announce the actual Skill-tool
# targets too, including after compaction, so the list above does not send
# automatic routing into a disable-model-invocation command (#857).
ROUTING="ARS routing: the mode slash commands above are for the user to type. For a matching natural-language request, invoke the core Skill before answering: academic-research-skills:academic-paper for paper planning, writing, revision (including the user's own request to edit one part of their manuscript), reviewer-response coaching, rebuttal audit, abstracts, literature reviews, format conversion, citation checks, and AI disclosure; academic-research-skills:academic-paper-reviewer for simulated peer review; academic-research-skills:deep-research for research and three-way scans; academic-research-skills:academic-pipeline for the full research-to-finalize pipeline; academic-research-skills:sr-screener for screening records (titles/abstracts, full texts) against a review's eligibility criteria, screening protocols, pilots, conflict adjudication, exclusion audits, and PRISMA selection counts. Pass the requested mode and user request as arguments, then read the selected mode's supporting prompt files from the loaded skill directory. Requests outside academic research and writing do not invoke ARS."
ANNOUNCE+=$'\n\n'"${ROUTING}"

# ---------------------------------------------------------------------------
# #892 routing core, read at runtime from its single source (see that file for
# why every SessionStart source carries it). A missing or unreadable file
# degrades to no block: the announce must never break. After compaction,
# resume, or a fork the lead-in limits it to a new request, so a run under way
# is not routed again.
# ---------------------------------------------------------------------------
# Builtins only (no dirname or sed), so the core survives a minimal PATH; a
# trailing CR is dropped, so a CRLF checkout yields the same block.
_ARS_DIR="${BASH_SOURCE[0]%/*}"
if [[ "${_ARS_DIR}" == "${BASH_SOURCE[0]}" ]]; then _ARS_DIR="."; fi
_CORE_FILE="${_ARS_DIR}/../shared/references/routing_core.md"
# Print the lines between the markers; fail when the end marker is missing.
read_routing_core() {
  local line="" inside=0
  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line%$'\r'}"
    if [[ "${line}" == "<!-- routing-core:end -->" && ${inside} -eq 1 ]]; then
      return 0
    elif [[ ${inside} -eq 1 ]]; then
      printf '%s\n' "${line}"
    elif [[ "${line}" == "<!-- routing-core:begin -->" ]]; then
      inside=1
    fi
  done < "$1"
  return 1
}
ROUTING_CORE=$(LC_ALL=C; read_routing_core "${_CORE_FILE}" 2>/dev/null) || ROUTING_CORE=""
# #1348: a session started at the root of an ARS checkout already loads the core
# from the project's .claude/CLAUDE.md. Point to that copy instead of sending
# the plugin's own, which can be a different version. Only a regular file is
# read: a pipe or a link to a device could block the session start.
if [[ -n "${CLAUDE_PROJECT_DIR:-}" && -f "${CLAUDE_PROJECT_DIR}/.claude/CLAUDE.md" ]]; then
  _PROJECT_CORE=$(LC_ALL=C; read_routing_core "${CLAUDE_PROJECT_DIR}/.claude/CLAUDE.md" 2>/dev/null) || _PROJECT_CORE=""
  if [[ -n "${_PROJECT_CORE}" ]]; then
    ROUTING_CORE="The routing core is in this project's \`.claude/CLAUDE.md\`: use that copy. If it is not in your context, read it there before you route a request."
  fi
fi
if [[ -n "${ROUTING_CORE}" ]]; then
  case "${SOURCE}" in
    compact|resume|fork)
      LEAD="ARS routing discipline, for a new natural-language request: apply it before invoking an ARS skill or dispatching an ARS agent. Messages inside a workflow already under way go to that workflow's active skill and are not routed again."
      ;;
    *)
      LEAD="ARS routing discipline: apply it before invoking an ARS skill or dispatching an ARS agent for a natural-language request."
      ;;
  esac
  ANNOUNCE+=$'\n\n'"${LEAD}"$'\n\n'"${ROUTING_CORE}"
fi

# ---------------------------------------------------------------------------
# Emit the JSON. We assemble it with a here-doc and a sentinel substitution
# rather than printf/jq to keep the output stable across Bash patch versions.
# additionalContext must be a JSON string — escape backslashes, double quotes,
# newlines.
# ---------------------------------------------------------------------------
escape_json() {
  local raw="$1"
  raw="${raw//\\/\\\\}"
  raw="${raw//\"/\\\"}"
  raw="${raw//$'\n'/\\n}"
  raw="${raw//$'\r'/}"
  # Defense-in-depth (belt-and-suspenders): the #544 checker's strict, bounded
  # version grammar already blocks control bytes upstream, but strip any
  # remaining raw C0 control bytes (0x01-0x1f) here too so nothing can corrupt
  # the JSON envelope. Real newlines were already converted to the literal
  # two-char `\n` above (bytes 0x5C 0x6E), so this drops only stray control
  # bytes, never legitimate text — and never the reminder's `\n\n` separator.
  #
  # `tr` is POSIX but not guaranteed on a constrained PATH (e.g. PATH=/bin on
  # macOS, where tr lives in /usr/bin): guard on `command -v tr` so the strip
  # is skipped when tr is absent rather than blowing up the whole pipeline and
  # returning an empty additionalContext (P2-b). Skipping is safe — this pass
  # is defense-in-depth on top of the upstream grammar, not the sole barrier.
  if command -v tr >/dev/null 2>&1; then
    raw="$(printf '%s' "${raw}" | LC_ALL=C tr -d '\001-\037')"
  fi
  printf '%s' "${raw}"
}

# C locale, for correctness and speed. In a locale such as Big5 or Shift_JIS a
# backslash byte can be the second byte of a character, and the substitutions
# above would leave it unescaped. The characters escaped here never occur
# inside a UTF-8 sequence, so UTF-8 text escapes to the same bytes, and bash
# 3.2 runs ${var//a/b} far faster on it in the C locale.
ESCAPED=$(LC_ALL=C; escape_json "${ANNOUNCE}")

SYSTEM_FIELD=""
if [[ -n "${SYSTEM_MSG}" ]]; then
  SYSTEM_FIELD="\"systemMessage\":\"$(LC_ALL=C; escape_json "${SYSTEM_MSG}")\","
fi

cat <<JSON
{${SYSTEM_FIELD}"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"${ESCAPED}"}}
JSON

exit 0
