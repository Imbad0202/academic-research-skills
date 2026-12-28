"""Tests for .claude/hooks/cloud_guard.py. They use a throwaway git repository and no network."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / ".claude/hooks/cloud_guard.py"
API = "gh api repos/Imbad0202/academic-research-skills"
UPSTREAM = "http://proxy@127.0.0.1:1234/git/Imbad0202/academic-research-skills"


def git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "core.hooksPath", os.devnull)
    git(tmp_path, "remote", "add", "origin", UPSTREAM)
    commit(tmp_path, "old zebracorp example", "base")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(tmp_path, "checkout", "-q", "-b", "work")
    return tmp_path


def commit(repo: Path, text: str, message: str, name: str = "a.md") -> None:
    (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def run(repo: Path, tool: str, tool_input: dict, **env: str) -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_REMOTE", "PRIVATE_TERMS")}
    base |= {"CLAUDE_CODE_REMOTE": "true", "PRIVATE_TERMS": "ZebraCorp|Example Private Council", "CLAUDE_PROJECT_DIR": str(repo)}
    call = json.dumps({"tool_name": tool, "tool_input": tool_input})
    return subprocess.run([sys.executable, str(GUARD)], input=call, env=base | env, cwd=repo, capture_output=True, text=True)


def bash(repo: Path, command: str, **env: str) -> int:
    return run(repo, "Bash", {"command": command}, **env).returncode


@pytest.mark.parametrize("command", [
    "gh pr merge 5 --squash",
    "cd x && gh pr merge 5",
    "gh pr comment 5 --body hi",
    "gh pr review 5 --approve",
    "gh issue comment 5 --body hi",
    "gh issue close 5",
    "gh release create v1",
    "gh workflow run x.yml",
    f"{API}/pulls/5/merge -X PUT",
    f"{API}/issues/5/comments -f body=hi",
    f"{API}/pulls/5/reviews --method POST",
    f"{API}/issues/5/comments --input body.json",
    f"{API}/git/refs/heads/main -XPATCH -f sha=1",
    "curl -X POST https://api.github.com/repos/o/r/issues/5/comments -d x",
    "git push origin main",
    "git push origin HEAD:main",
    "git push origin work:refs/heads/main",
    "git push --force origin work",
    "git push origin +work",
    "git push origin --delete work",
    "git push --tags",
    "git -C . push origin main",
    "git commit -m x && git push origin work",
    f"{API}/issues --method GET -f state=open; {API}/issues/5/comments -f body=hi",
])
def test_blocked_commands(repo: Path, command: str) -> None:
    assert bash(repo, command) == 2


@pytest.mark.parametrize("command", [
    "ls -la",
    "git status",
    "git commit -m 'push the button'",
    "gh pr view 5",
    "gh run list",
    f"{API}/pulls/5",
    f"{API}/issues/5/comments --jq '.[].body'",
    f"{API}/issues --method GET -f state=open",
    f"{API}/pulls -f title=Fix -f head=work -f base=main -f body=Text",
    "git push origin work",
    "git push -u origin work",
    "git push",
    "pytest scripts/test_cloud_guard.py -q",
])
def test_allowed_commands(repo: Path, command: str) -> None:
    commit(repo, "clean text", "clean message")
    result = run(repo, "Bash", {"command": command})
    assert result.returncode == 0, result.stderr


def test_push_from_main_is_blocked(repo: Path) -> None:
    git(repo, "checkout", "-q", "main")
    assert bash(repo, "git push") == 2


@pytest.mark.parametrize("text, message, name", [
    ("about ZEBRACORP", "m", "a.md"),
    ("the example private\ncouncil", "m", "b.md"),
    ("clean", "for zebracorp", "c.md"),
    ("clean", "m", "zebracorp.md"),
    ("", "m", "zebracorp-empty.md"),
])
def test_private_term_stops_a_push(repo: Path, text: str, message: str, name: str) -> None:
    commit(repo, text, message, name)
    result = run(repo, "Bash", {"command": "git push origin work"})
    assert result.returncode == 2
    assert "zebracorp" not in result.stderr.lower()


def test_term_that_a_later_commit_removes_still_stops_the_push(repo: Path) -> None:
    commit(repo, "zebracorp", "one", "b.md")
    commit(repo, "clean", "two", "b.md")
    assert bash(repo, "git push origin work") == 2


def test_removing_a_private_term_can_be_pushed(repo: Path) -> None:
    commit(repo, "clean", "clean")
    (repo / "zebracorp.md").write_text("x", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add")
    git(repo, "update-ref", "refs/remotes/origin/work", "HEAD")
    git(repo, "rm", "-q", "zebracorp.md")
    git(repo, "commit", "-q", "-m", "remove")
    assert bash(repo, "git push origin work") == 0


def test_merge_from_main_does_not_count_old_upstream_text(repo: Path) -> None:
    commit(repo, "clean", "work", "b.md")
    git(repo, "checkout", "-q", "main")
    commit(repo, "zebracorp upstream", "upstream", "c.md")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "work")
    git(repo, "merge", "-q", "--no-edit", "main")
    assert bash(repo, "git push origin work") == 0


def test_text_added_inside_a_merge_commit_is_checked(repo: Path) -> None:
    commit(repo, "work version", "work")
    git(repo, "checkout", "-q", "main")
    commit(repo, "main version", "upstream")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "work")
    subprocess.run(["git", "merge", "-q", "main"], cwd=repo, capture_output=True)
    commit(repo, "zebracorp in the resolution", "merge")
    assert bash(repo, "git push origin work") == 2


def test_binary_file_is_not_pushed(repo: Path) -> None:
    (repo / "x.bin").write_bytes(b"\0\1zebracorp")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "binary")
    assert bash(repo, "git push origin work") == 2


def test_private_term_in_a_pull_request(repo: Path) -> None:
    assert bash(repo, f"{API}/pulls -f title=ZebraCorp -f head=work -f base=main") == 2
    assert bash(repo, f"{API}/pulls -f title=x -f head=work -f base=main -F body=@pr.md") == 2


def test_without_terms_nothing_is_published(repo: Path) -> None:
    commit(repo, "clean", "clean")
    assert bash(repo, "git push origin work", PRIVATE_TERMS=" | ") == 2
    assert bash(repo, f"{API}/pulls -f title=x", PRIVATE_TERMS="") == 2
    assert bash(repo, "git status", PRIVATE_TERMS="") == 0


@pytest.mark.parametrize("tool, tool_input, code", [
    ("mcp__github__get_issue", {}, 0),
    ("mcp__github__list_pull_requests", {}, 0),
    ("mcp__github__pull_request_read", {}, 0),
    ("mcp__github__create_pull_request", {"title": "Fix", "body": "Text"}, 0),
    ("mcp__github__create_pull_request", {"title": "Fix", "body": "ZebraCorp"}, 2),
    ("mcp__github__push_files", {"branch": "work", "files": []}, 0),
    ("mcp__github__push_files", {"branch": "main", "files": []}, 2),
    ("mcp__github__create_or_update_file", {"content": "x"}, 2),
    ("mcp__github__add_issue_comment", {"body": "x"}, 2),
    ("mcp__github__merge_pull_request", {}, 2),
    ("mcp__github__something_new", {}, 2),
    ("mcp__calendar__create_event", {}, 0),
])
def test_github_tools(repo: Path, tool: str, tool_input: dict, code: int) -> None:
    assert run(repo, tool, tool_input).returncode == code


def test_inactive_outside_the_cloud_and_in_forks(repo: Path) -> None:
    assert bash(repo, "gh pr merge 5", CLAUDE_CODE_REMOTE="") == 0
    git(repo, "remote", "set-url", "origin", "https://github.com/someone/academic-research-skills")
    assert bash(repo, "gh pr merge 5") == 0
    git(repo, "remote", "remove", "origin")
    assert bash(repo, "gh pr merge 5") == 2


def test_bad_input_is_blocked(repo: Path) -> None:
    env = os.environ | {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_PROJECT_DIR": str(repo)}
    done = subprocess.run([sys.executable, str(GUARD)], input="not json", env=env, cwd=repo, capture_output=True, text=True)
    assert done.returncode == 2


@pytest.mark.skipif(os.name == "nt", reason="the hook command needs a POSIX shell")
@pytest.mark.parametrize("remote, code", [("true", 2), ("", 0)])
def test_the_command_in_settings_runs_the_guard(repo: Path, remote: str, code: int) -> None:
    hooks = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert [h["matcher"] for h in hooks] == ["Bash|mcp__.*"]
    git(repo, "remote", "set-url", "origin", UPSTREAM)
    env = os.environ | {"CLAUDE_CODE_REMOTE": remote, "CLAUDE_PROJECT_DIR": str(ROOT), "PATH": os.environ["PATH"]}
    call = json.dumps({"tool_name": "Bash", "tool_input": {"command": "gh pr merge 5"}})
    command = hooks[0]["hooks"][0]["command"].replace('python3', f'"{sys.executable}"', 1)
    origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout
    if remote and "Imbad0202/academic-research-skills" not in origin:
        pytest.skip("this checkout is a fork, where the guard is inactive")
    done = subprocess.run(["sh", "-c", command], input=call, env=env, cwd=repo, capture_output=True, text=True)
    assert done.returncode == code, done.stderr
