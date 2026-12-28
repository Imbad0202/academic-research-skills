#!/usr/bin/env python3
"""Keep a maintainer's Claude cloud session from publishing anything directly.

A PreToolUse hook for Bash and MCP tools. .claude/settings.json runs it only where
ARS_CLOUD_GUARD=1, a variable that the maintainer sets in the cloud environment. Everywhere
else it does nothing.

It works from a short list of what may pass, not from a list of what to stop:
- gh passes only as one of the reads in GH_READ, written in that form.
- git passes unless the word push comes after it in the command.
- A command with the address of the GitHub API does not pass.
- A tool of a GitHub server passes only if its name says that it reads.
The session publishes a branch, a pull request or a comment with scripts/cloud_publish.py, which
checks exactly what it sends. The maintainer merges, closes and releases by hand.

The hook looks at the plain text of a command, without the quotation marks, and does not try to
understand the shell. So it also blocks a command that only has such words in it, for example in
a commit message. That is on purpose: the text can go into a file.

It stops ordinary mistakes. It is not a sandbox: a session that sets out to get around it can.
Exit code 0 allows the call and 2 blocks it.
"""
from __future__ import annotations

import json
import re
import sys

HOW = """Blocked by .claude/hooks/cloud_guard.py: a cloud session does not push or write to GitHub directly.
- Push new commits: python3 scripts/cloud_publish.py
- Push and open a pull request: python3 scripts/cloud_publish.py --title TITLE --body-file FILE
- Comment: show the maintainer the exact text, and after they approve it run
  python3 scripts/cloud_publish.py --comment NUMBER --body-file FILE
- Read from GitHub: gh api PATH with the parameters in the URL (...?state=open) and no -X, -f or
  -F, gh search, or gh pr|issue|run|workflow|release|repo|label|cache with view, list, diff,
  checks, status, watch, download or checkout as the next word. Options such as -R come after.
- If the command only has such words in it (gh, git with push, or the API address), write the text
  to a file with the Write tool and use git commit -F FILE or --title "$(cat FILE)", or search
  with the Grep tool. Run other commands in a separate call.
The maintainer merges, closes and releases by hand."""

GIT_PUSH = re.compile(r"\bgit\b.*\spush(?![\w.-])", re.S)
GH = re.compile(r"(?<![\w.-])gh(?![\w./-])")
GH_READ = re.compile(
    r"gh\s+(?:api|search|(?:pr|issue|run|workflow|release|repo|label|cache)"
    r"\s+(?:view|list|diff|checks|status|watch|download|checkout))(?![\w-])"
)
GH_API = re.compile(r"\bgh\s+api\b")
API_WRITE = re.compile(r"(?<![\w-])(?:-i?[XfF]|--(?:method|field|raw-field|input)\b)")
API_ADDRESS = re.compile(r"\b(?:api|uploads)\.github\.com\b")
READ_TOOL = re.compile(r"(?:get|list|search|read)(?:_\w+)?|(?:issue|pull_request)_read")


def command_publishes(command: str) -> bool:
    text = re.sub(r"[\"'\\]", "", command)
    return bool(
        GIT_PUSH.search(text)
        or any(not GH_READ.match(text, found.start()) for found in GH.finditer(text))
        or (GH_API.search(text) and API_WRITE.search(text))
        or API_ADDRESS.search(text)
    )


def blocks(call: dict) -> bool:
    name, tool_input = call["tool_name"], call.get("tool_input") or {}
    if name == "Bash":
        return command_publishes(tool_input["command"])
    github = name.startswith("mcp__") and "github" in name.lower()
    return github and not READ_TOOL.fullmatch(name.rsplit("__", 1)[-1])


if __name__ == "__main__":
    try:
        blocked = blocks(json.load(sys.stdin))
    except Exception as error:  # A guard that crashes must not let the call through.
        print(f"{HOW}\n(The guard failed: {type(error).__name__}.)", file=sys.stderr)
        sys.exit(2)
    if blocked:
        print(HOW, file=sys.stderr)
        sys.exit(2)
