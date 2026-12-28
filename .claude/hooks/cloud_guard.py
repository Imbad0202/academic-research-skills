#!/usr/bin/env python3
"""Keep a maintainer's Claude cloud session from publishing anything directly.

A PreToolUse hook for Bash and MCP tools. .claude/settings.json runs it only where
ARS_CLOUD_GUARD=1, a variable that the maintainer sets in the cloud environment. Everywhere
else it does nothing.

It blocks git push and every GitHub write. The session publishes a branch, a pull request or a
comment with scripts/cloud_publish.py, which checks exactly what it sends. The maintainer
merges, closes and releases by hand.

It stops ordinary mistakes. It is not a sandbox: a session that sets out to get around it can.
Exit code 0 allows the call and 2 blocks it.
"""
from __future__ import annotations

import json
import re
import shlex
import sys

HOW = (
    "Blocked by .claude/hooks/cloud_guard.py. To publish your branch, run "
    "`python3 scripts/cloud_publish.py --title TITLE --body-file FILE`. To comment, show the "
    "maintainer the exact text, and after they approve it run the script with `--comment NUMBER "
    "--body-file FILE`. The maintainer merges, closes and releases by hand."
)
GH_READ = {"view", "list", "diff", "checks", "status", "download", "watch", "clone", "checkout", "search"}
GH_GROUPS = {"pr", "issue", "release", "repo", "label", "workflow", "run", "secret", "variable", "gist", "ruleset", "cache"}
API_FIELD = re.compile(r"-[fF].*|--(?:raw-)?field(?:=.*)?|--input(?:=.*)?")
CURL_WRITE = re.compile(r"-[dFT].*|--(?:data|form|json|upload-file).*")
GITHUB_API = re.compile(r"\b(?:api|uploads)\.github\.com\b")
READ_TOOL = re.compile(r"(?:^|_)(?:get|list|search|read)(?:_|$)", re.I)
HERE_DOCUMENT = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2(?=\n|$|\))", re.S)
# For text that shlex cannot read, such as a here-document with an apostrophe.
ROUGH = re.compile(r"\bgit\s+push\b|\bgh\s+(?:pr\s+(?:merge|comment|review|create)|issue\s+(?:comment|create|close)|release\s+create)\b")


def method(words: list[str]) -> str:
    found = ""
    for i, word in enumerate(words):
        if word in ("-X", "--method", "--request"):
            found = words[i + 1] if i + 1 < len(words) else ""
        elif m := re.match(r"(?:-X=?|--method=|--request=)(.+)", word):
            found = m[1]
    return found.upper()


def publishes(words: list[str]) -> bool:
    """Whether one simple command, already split into words, pushes or writes to GitHub."""
    for i, word in enumerate(words):
        name, rest = word.rsplit("/", 1)[-1], words[i + 1:]
        if name == "git":
            while rest and rest[0].startswith("-"):
                rest = rest[2:] if rest[0] in ("-C", "-c", "--git-dir", "--work-tree") else rest[1:]
            if rest[:1] == ["push"]:
                return True
        elif name == "gh":
            while rest and rest[0] != "api" and rest[0] not in GH_GROUPS:
                rest = rest[1:]  # An option such as -R owner/repo.
            if rest[:1] == ["api"]:
                verb = method(rest)
                if verb not in ("", "GET") or (not verb and any(API_FIELD.fullmatch(w) for w in rest)):
                    return True
            elif len(rest) > 1 and rest[1] not in GH_READ and not rest[1].startswith("-"):
                return True
        elif name in ("curl", "wget") and any(GITHUB_API.search(w) for w in rest):
            verb = method(rest)
            if verb not in ("", "GET") or (not verb and any(CURL_WRITE.fullmatch(w) for w in rest)):
                return True
        elif name in ("sh", "bash", "zsh") and "-c" in rest[:-1]:
            if command_publishes(rest[rest.index("-c") + 1]):
                return True
    return False


def command_publishes(command: str) -> bool:
    command = HERE_DOCUMENT.sub(r"\3", command)
    try:
        lexer = shlex.shlex(command.replace("\\\n", " ").replace("\n", " ; "), posix=True, punctuation_chars=True)
        lexer.whitespace_split, lexer.commenters = True, ""
        words = list(lexer)
    except ValueError:
        return bool(ROUGH.search(command))
    simple: list[list[str]] = [[]]
    for word in words:
        if word and set(word) <= set("();<>|&"):
            simple.append([])
        else:
            simple[-1].append(word)
    return any(publishes(part) for part in simple)


def blocks(call: dict) -> bool:
    name, tool_input = call["tool_name"], call.get("tool_input") or {}
    if name == "Bash":
        return command_publishes(tool_input.get("command", ""))
    github = name.startswith("mcp__") and "github" in name.lower()
    return github and not READ_TOOL.search(name.rsplit("__", 1)[-1])


if __name__ == "__main__":
    try:
        blocked = blocks(json.load(sys.stdin))
    except Exception as error:  # A guard that crashes must not let the call through.
        print(f"{HOW} (The guard failed: {type(error).__name__}.)", file=sys.stderr)
        sys.exit(2)
    if blocked:
        print(HOW, file=sys.stderr)
        sys.exit(2)
