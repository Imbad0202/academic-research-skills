#!/usr/bin/env python3
"""Push the current work branch, open a pull request or post a comment, after a check for private terms.

A maintainer's Claude cloud session uses this instead of git push (see
.claude/hooks/cloud_guard.py). The check covers what is sent, and only that is sent: the branch
name, and for every new commit its message, author, committer, file names and file contents, and
the title and body of the pull request. For a comment it covers the text.

PRIVATE_TERMS holds the terms, one per line or separated by "|". It is a variable of the cloud
environment, so this repository names no term. Without it nothing is sent.

  python3 scripts/cloud_publish.py                                  push only
  python3 scripts/cloud_publish.py --title TITLE --body-file FILE   push and open a pull request
  python3 scripts/cloud_publish.py --comment NUMBER --body-file FILE
                                    comment on an issue or pull request; nothing is pushed

Show the maintainer the exact text of a comment first, and post it only after they approve it.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = "Imbad0202/academic-research-skills"


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def flat(text: str) -> str:
    return " ".join(text.split()).casefold()


def private_terms() -> list[str]:
    terms = [flat(t) for t in re.split(r"[|\n]", os.environ.get("PRIVATE_TERMS", "")) if t.strip()]
    if not terms:
        sys.exit("Nothing was sent: PRIVATE_TERMS is not set in this environment.")
    return terms


def count(terms: list[str], text: str) -> int:
    clean = flat(text)
    return sum(clean.count(t) for t in terms)


def file_at(commit: str, path: str) -> bytes | None:
    """The file in that commit, or None if the commit does not have it."""
    entry = git("ls-tree", "-z", "--full-tree", commit, "--", path).split(None, 3)
    if len(entry) < 3:
        return None
    return git("cat-file", "blob", entry[2].decode()) if entry[1] == b"blob" else b""


def commit_problem(commit: str, terms: list[str]) -> str:
    """What stops this commit, without naming the term."""
    if count(terms, git("show", "-s", "--format=%an %ae %cn %ce%n%B", commit).decode("utf-8", "replace")):
        return "its message, author or committer has a private term"
    parents = git("rev-parse", f"{commit}^@").decode().split() or [git("hash-object", "-t", "tree", "/dev/null").decode().strip()]
    # In a merge, only a file that differs from every parent holds text that the merge added.
    changed = [set(git("diff", "--name-only", "--no-renames", "-z", p, commit).decode("utf-8", "replace").split("\0")) - {""} for p in parents]
    for path in sorted(set.intersection(*changed)):
        new = file_at(commit, path)
        if new is None:
            continue
        if b"\0" in new:
            return "it adds or changes a binary file, which cannot be checked"
        old = [o for p in parents if (o := file_at(p, path)) is not None]
        if not old and count(terms, path):
            return "a file name has a private term"
        # Compare counts, so that text which the public repository already has can stay.
        before = max((count(terms, o.decode("utf-8", "replace")) for o in old), default=0)
        if count(terms, new.decode("utf-8", "replace")) > before:
            return "a file has a new private term"
    return ""


def post(path: str, fields: dict[str, str]) -> None:
    command = ["gh", "api", f"repos/{REPOSITORY}/{path}", "--method", "POST", "--input", "-", "--jq", ".html_url"]
    subprocess.run(command, input=json.dumps(fields).encode(), check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--title")
    what.add_argument("--comment", type=int, metavar="NUMBER")
    parser.add_argument("--body-file", type=Path)
    args = parser.parse_args()
    if bool(args.title or args.comment) != bool(args.body_file):
        parser.error("--body-file goes with --title or --comment")
    terms = private_terms()
    body = args.body_file.read_text(encoding="utf-8") if args.body_file else ""
    if args.comment:
        if count(terms, body):
            sys.exit("Nothing was sent: the comment has a private term.")
        post(f"issues/{args.comment}/comments", {"body": body})
        return 0

    head = git("rev-parse", "HEAD").decode().strip()
    branch = git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    if branch in ("HEAD", "main"):
        sys.exit("Nothing was sent: switch to a work branch first.")
    if count(terms, f"{branch} | {args.title or ''} | {body}"):
        sys.exit("Nothing was sent: the branch name, title or body has a private term.")
    for commit in git("rev-list", head, "--not", "--remotes=origin").decode().split():
        if problem := commit_problem(commit, terms):
            sys.exit(f"Nothing was sent: commit {commit[:12]}: {problem}. Rewrite the commit; a later fix would still publish it.")

    git("push", "--no-follow-tags", "origin", f"{head}:refs/heads/{branch}")
    print(f"Pushed {head[:12]} to {branch}.")
    if args.title:
        post("pulls", {"title": args.title, "body": body, "head": branch, "base": "main"})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(f"Stopped: {error.cmd[0]} failed with exit code {error.returncode}. See its message above.")
