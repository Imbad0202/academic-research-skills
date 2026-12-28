#!/usr/bin/env python3
"""Keep a maintainer's Claude cloud session from publishing anything directly.

A PreToolUse hook for Bash and MCP tools. .claude/settings.json runs it only where
ARS_CLOUD_GUARD=1, a variable that the maintainer sets in the cloud environment. Everywhere
else it does nothing.

It blocks git push and every GitHub write. The session publishes a branch, a pull request or a
comment with scripts/cloud_publish.py, which checks exactly what it sends. The maintainer
merges, closes and releases by hand.

It looks at the plain text of a command and does not try to understand the shell. So a command
that only mentions a blocked one is blocked too, for example in a commit message. That is on
purpose: the text can go into a file, and nothing depends on how a command is quoted.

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
- Read from GitHub: gh api with the parameters in the URL (...?state=open) and no -X, -f or -F.
- If the command only mentions a blocked command, write that text to a file with the Write tool
  (git commit -F FILE), or search with the Grep tool. Run other commands in a separate call.
The maintainer merges, closes and releases by hand."""

OPTIONS = r"(?:\s+(?:-[CcR]|--repo|--git-dir|--work-tree)\s+\S+|\s+-\S+)*"
GIT_PUSH = re.compile(rf"\bgit{OPTIONS}\s+push\b")
GH_GROUP = re.compile(
    rf"\bgh{OPTIONS}\s+(?:pr|issue|release|repo|label|workflow|run|secret|variable|gist|ruleset|cache|project|discussion)"
    rf"{OPTIONS}\s+([a-z][\w-]*)"
)
GH_READ = {"view", "list", "diff", "checks", "status", "download", "watch", "checkout"}
GH_API = re.compile(rf"\bgh{OPTIONS}\s+api\b")
API_WRITE = re.compile(r"\s(?:-i?[XfF]|--(?:method|field|raw-field|input)\b)")
GITHUB_HOST = re.compile(r"\b(?:api|uploads)\.github\.com\b")
HTTP_CLIENT = re.compile(r"\b(?:curl|wget|requests|urllib)\b")
READ_TOOL = re.compile(r"(?:get|list|search|read)(?:_\w+)?|(?:issue|pull_request)_read")


def command_publishes(command: str) -> bool:
    text = command.replace("\\\n", " ")
    return bool(
        GIT_PUSH.search(text)
        or any(verb not in GH_READ for verb in GH_GROUP.findall(text))
        or (GH_API.search(text) and API_WRITE.search(text))
        or (GITHUB_HOST.search(text) and HTTP_CLIENT.search(text))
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
