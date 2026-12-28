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
import unicodedata
from pathlib import Path

REPOSITORY = "Imbad0202/academic-research-skills"


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def flat(text: str) -> str:
    """Lower case, with one form of each letter and one space for any separator, as in a file name."""
    return re.sub(r"[\s_./-]+", " ", unicodedata.normalize("NFKC", text)).strip().casefold()


def private_terms() -> list[str]:
    terms = [t for part in re.split(r"[|\n]", os.environ.get("PRIVATE_TERMS", "")) if (t := flat(part))]
    if not terms:
        sys.exit("Nothing was sent: PRIVATE_TERMS is not set in this environment.")
    return terms


def has_term(terms: list[str], text: str, before: tuple[str, ...] = ()) -> bool:
    """Whether a term occurs in text, more often than in every text of before."""
    new, old = flat(text), [flat(b) for b in before]
    return any(new.count(t) > max((o.count(t) for o in old), default=0) for t in terms)


def changes(parent: str, commit: str) -> dict[str, list[str]]:
    """For every path that differs: old mode, new mode, old object, new object, status."""
    raw = git("diff-tree", "-r", "-z", "--raw", parent, commit).decode()
    fields = raw.split("\0")
    return {path: entry[1:].split() for entry, path in zip(fields[::2], fields[1::2])}


def content(mode: str, blob: str) -> bytes | None:
    """The file, or None if there is none on this side of the change."""
    return None if mode == "000000" else git("cat-file", "blob", blob)


def commit_problem(commit: str, terms: list[str]) -> str:
    """What stops this commit, without naming the term."""
    if has_term(terms, git("cat-file", "commit", commit).decode()):
        return "its message, author or committer has a private term"
    parents = git("rev-parse", f"{commit}^@").decode().split() or [git("hash-object", "-t", "tree", "/dev/null").decode().strip()]
    changed = [changes(parent, commit) for parent in parents]
    # In a merge, only a file that differs from every parent holds text that the merge added.
    for path in sorted(set.intersection(*map(set, changed))):
        new = content(changed[0][path][1], changed[0][path][3])
        if new is None:
            continue
        if b"\0" in new:
            return "it adds or changes a binary file, which cannot be checked"
        old = [o for c in changed if (o := content(c[path][0], c[path][2])) is not None]
        if not old and has_term(terms, path):
            return "a file name has a private term"
        # Text that the public repository already has can stay.
        if has_term(terms, new.decode(), tuple(o.decode("utf-8", "replace") for o in old)):
            return "a file has a new private term"
    return ""


def post(path: str, fields: dict[str, str]) -> None:
    command = ["gh", "api", f"repos/{REPOSITORY}/{path}", "--method", "POST", "--input", "-", "--jq", ".html_url"]
    subprocess.run(command, input=json.dumps(fields).encode(), check=True)


def issue_number(value: str) -> int:
    number = int(value)
    if number < 1:
        raise ValueError
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--title")
    what.add_argument("--comment", type=issue_number, metavar="NUMBER")
    parser.add_argument("--body-file", type=Path)
    args = parser.parse_args()
    if (args.title is None and args.comment is None) != (args.body_file is None):
        parser.error("--body-file goes with --title or --comment")
    terms = private_terms()
    body = args.body_file.read_text(encoding="utf-8") if args.body_file else ""
    if args.body_file and not body.strip() or args.title is not None and not args.title.strip():
        sys.exit("Nothing was sent: the title or the text is empty.")
    if args.comment:
        if has_term(terms, body):
            sys.exit("Nothing was sent: the comment has a private term.")
        post(f"issues/{args.comment}/comments", {"body": body})
        return 0

    head = git("rev-parse", "HEAD").decode().strip()
    ref = git("rev-parse", "--symbolic-full-name", "HEAD").decode().removesuffix("\n")
    if ref in ("HEAD", "refs/heads/main"):
        sys.exit("Nothing was sent: switch to a work branch first.")
    branch = ref.removeprefix("refs/heads/")
    if has_term(terms, f"{branch} | {args.title or ''} | {body}"):
        sys.exit("Nothing was sent: the branch name, title or body has a private term.")
    # A commit is old only if a branch of origin still has it.
    git("fetch", "--quiet", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")
    for commit in git("rev-list", head, "--not", "--remotes=origin").decode().split():
        if problem := commit_problem(commit, terms):
            sys.exit(f"Nothing was sent: commit {commit[:12]}: {problem}. Rewrite the commit; a later fix would still publish it.")

    git("push", "--no-follow-tags", "origin", f"{head}:{ref}")
    print(f"Pushed {head[:12]} to {branch}.")
    if args.title:
        post("pulls", {"title": args.title, "body": body, "head": branch, "base": "main"})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(f"Stopped: {error.cmd[0]} failed with exit code {error.returncode}. See its message above.")
    except UnicodeDecodeError:
        sys.exit("Stopped: a text is not UTF-8, so it cannot be checked.")
    except OSError as error:
        sys.exit(f"Stopped: {error.strerror or type(error).__name__}.")
