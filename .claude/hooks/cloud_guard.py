#!/usr/bin/env python3
"""Limit what a maintainer's Claude cloud session can publish from this repository.

A PreToolUse hook. It acts only in a Claude cloud session (CLAUDE_CODE_REMOTE=true) whose
origin is the upstream repository, so local sessions and contributors' forks are unaffected.

There, the session can push a work branch and open a pull request. It cannot merge, comment,
push to main or change anything else on GitHub: the maintainer does that by hand. Text on its
way to GitHub is also checked against PRIVATE_TERMS, an environment variable of the cloud
environment with one term per line or separated by "|". Without it, nothing can be pushed.

It stops ordinary mistakes. It is not a sandbox: a session that sets out to get around it can.
Exit code 0 allows the call and 2 blocks it.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

UPSTREAM = re.compile(r"[/:]Imbad0202/academic-research-skills(?:\.git)?/?$", re.I)
PULLS = re.compile(r"/?repos/[\w.-]+/[\w.-]+/pulls")
# One push or one API call, with nothing chained to it, so that what is checked is what runs.
CHAINED = re.compile(r"[;&|`\n<>]|\$\(")
GIT_PUSH = re.compile(r"\bgit(?:\s+-\S+(?:\s+[^-\s]\S*)?)*\s+push\b")
GH_API = re.compile(r"\bgh\s+api\b")
GH_WRITE = re.compile(
    r"\bgh\s+(?:pr|issue|release|repo|label|workflow|run|secret|variable|gist|ruleset|cache)\s+"
    r"(?!view\b|list\b|diff\b|checks\b|status\b|download\b|watch\b|clone\b)[a-z-]+"
)
API_WRITE = re.compile(r"(?:^|\s)(?:-X|--method|-f|-F|--field|--raw-field|--input)")
API_GET = re.compile(r"(?:-X|--method)[\s=]*GET\b", re.I)
RAW_HTTP = re.compile(r"\b(?:api|uploads)\.github\.com\b")
READ_TOOL = re.compile(r"(?:^|_)(?:get|list|search|read)(?:_|$)", re.I)
TEXT_TOOLS = ("create_pull_request", "create_branch", "push_files", "create_or_update_file")


class Blocked(Exception):
    pass


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace", timeout=60)
    if done.returncode:
        raise Blocked("git could not list what would be published")
    return done.stdout


def is_upstream() -> bool:
    try:
        return bool(UPSTREAM.search(git("remote", "get-url", "origin").strip()))
    except (Blocked, OSError, subprocess.SubprocessError):
        return True  # Unknown origin: keep the limits on.


def flat(text: str) -> str:
    return " ".join(text.split()).casefold()


def check_terms(text: str) -> None:
    terms = [flat(t) for t in re.split(r"[|\n]", os.environ.get("PRIVATE_TERMS", "")) if t.strip()]
    if not terms:
        raise Blocked("PRIVATE_TERMS is not set in this cloud environment, so nothing can be published")
    if any(t in flat(text) for t in terms):
        # Do not repeat the term: this message can end up in a public place.
        raise Blocked("the text contains a private term; remove it, also from the commit messages")


def check_push(command: str) -> None:
    if CHAINED.search(command.strip()):
        raise Blocked("run git push alone, without other commands, so that the commits can be checked first")
    words = command.split()[1:]
    if any(re.fullmatch(r"-f|--force.*|--mirror|--all|--tags|--delete|-d|\+.*|:.*", w) for w in words):
        raise Blocked("only a plain push of a work branch is allowed")
    target = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    refs = [w for w in words if not w.startswith("-") and w not in ("push", "origin")]
    if any(re.search(r"(?:^|[:/])main$", w) for w in refs) or (not refs and target == "main"):
        raise Blocked("the maintainer merges into main by hand; push a work branch")
    check_terms(command + "\n" + new_text())


def new_text() -> str:
    """Messages, file names and added lines of every commit that no remote has yet."""
    new = ("--branches", "HEAD", "--not", "--remotes")
    # --cc shows what a merge commit itself changed, without the text that it brings in.
    patch = git("log", "--cc", "--unified=0", "--no-color", "--no-ext-diff", "--no-textconv", "--format=", *new)
    if re.search(r"^Binary files .+ differ$", patch, re.M):
        raise Blocked("a new commit has a binary file, which cannot be checked")
    added = "\n".join(m[1] for m in re.finditer(r"^ ?\+{1,2}(.*)$", patch, re.M))
    names = git("log", "--name-only", "--diff-filter=d", "--format=", *new)
    return "\n".join((git("log", "--format=%an %ae%n%B", *new), names, added))


def check_api(command: str) -> None:
    if not API_WRITE.search(command):
        return
    if len(GH_API.findall(command)) > 1:
        raise Blocked("run one gh api call at a time when a call has fields")
    if API_GET.search(command):
        return
    words = command.split()
    if not any(PULLS.fullmatch(w.strip("'\"")) for w in words):
        raise Blocked("in this session, gh api can only read or open a pull request")
    if re.search(r"--input|=@", command):
        raise Blocked("put the pull request text in the command itself, so that it can be checked")
    check_terms(command)


def check_bash(command: str) -> None:
    if GIT_PUSH.search(command):
        check_push(command)
    if GH_WRITE.search(command):
        raise Blocked("the maintainer merges, comments and publishes by hand; write the draft in the conversation")
    if GH_API.search(command):
        check_api(command)
    elif RAW_HTTP.search(command) and re.search(r"\b(?:curl|wget|python3?|node)\b", command):
        raise Blocked("use gh api for GitHub")


def check_tool(name: str, tool_input: dict) -> None:
    action = name.rsplit("__", 1)[-1]
    if action in TEXT_TOOLS:
        if action in ("push_files", "create_or_update_file") and tool_input.get("branch") in (None, "", "main"):
            raise Blocked("the maintainer merges into main by hand; use a work branch")
        check_terms(json.dumps(tool_input, ensure_ascii=False))
    elif not READ_TOOL.search(action):
        raise Blocked("the maintainer merges, comments and publishes by hand; write the draft in the conversation")


def main() -> int:
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return 0
    try:
        call = json.load(sys.stdin)
        name, tool_input = call["tool_name"], call.get("tool_input") or {}
        github_tool = name.startswith("mcp__") and "github" in name.lower()
        if (name != "Bash" and not github_tool) or not is_upstream():
            return 0
        if name == "Bash":
            check_bash(tool_input.get("command", ""))
        else:
            check_tool(name, tool_input)
    except Blocked as reason:
        print(f"Blocked by .claude/hooks/cloud_guard.py: {reason}.", file=sys.stderr)
        return 2
    except Exception as error:  # A guard that crashes must not let the call through.
        print(f"Blocked by .claude/hooks/cloud_guard.py: it failed ({type(error).__name__}).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    os.chdir(Path(os.environ.get("CLAUDE_PROJECT_DIR") or "."))
    sys.exit(main())
