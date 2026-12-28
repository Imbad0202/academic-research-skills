"""Tests for .claude/hooks/cloud_guard.py and scripts/cloud_publish.py.

They use throwaway git repositories and a fake gh. Nothing reaches the network.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / ".claude/hooks/cloud_guard.py"
PUBLISH = ROOT / "scripts/cloud_publish.py"
API = "gh api repos/Imbad0202/academic-research-skills"
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in ("ARS_CLOUD_GUARD", "PRIVATE_TERMS")}


# --- The guard ---

def guard(tool: str, tool_input: dict) -> int:
    call = json.dumps({"tool_name": tool, "tool_input": tool_input})
    done = subprocess.run([sys.executable, str(GUARD)], input=call, capture_output=True, text=True)
    assert (done.returncode == 2) == ("cloud_publish.py" in done.stderr), done.stderr
    return done.returncode


@pytest.mark.parametrize("command", [
    "git push",
    "git push -uf origin work",
    'git push origin "HEAD:main"',
    "git -C . push origin main",
    "git -c a.b=c --no-pager push",
    "git --git-dir=.git push",
    'git -C "$(git rev-parse --show-toplevel)" push origin HEAD:main',
    'git -C "my project" "push"',
    "git -C stash push origin HEAD:main",
    'git -C "$(\n  git rev-parse --show-toplevel\n)" push',
    "git \\\n  push",
    "git commit -m x && git push",
    "git add .\ngit push",
    "timeout 60 /usr/bin/git push",
    "GIT_TRACE=1 git push",
    "bash -lc 'git push origin work'",
    'OUT="$(git push origin HEAD 2>&1)"',
    "OUT=`git push`",
    "# Let's push\ngit push\n# That's done",
    "cat <<EOF\nit's text\nEOF\ngit push",
    "gh pr merge 5 --squash",
    "/usr/bin/gh pr merge 5",
    'gh -R "$(cat repo.txt)" pr merge 5 --squash',
    'gh pr -R "$(cat repo.txt)" merge 5',
    "gh codespace create --repo o/r",
    "gh some-new-group create",
    "gh pr view-and-merge 5",
    "echo 5 | xargs gh pr merge",
    "gh -R o/r pr merge 5",
    "gh pr -R o/r merge 5",
    "gh issue --repo o/r comment 5 --body hi",
    "gh issue --repo=o/r close 5",
    'URL="$(gh pr create --title x --body y)"',
    "gh pr edit 5 --title x",
    "gh pr list && gh pr merge 5",
    "gh release create v1",
    "gh workflow run x.yml",
    "gh label clone o/r",
    f"{API}/pulls/5/merge -X PUT",
    f"{API}/issues/5/comments -f body=hi",
    f"{API}/issues/5/comments -f body='Please use --method GET for this query.'",
    f"{API}/pulls/5/reviews --method=POST",
    f"{API}/issues/5/comments --input body.json",
    f"{API}/issues/5/comments --raw-field body=hi",
    f'{API}/issues/5/comments "--raw-field=body=Thanks for the fix"',
    f"{API}/issues/5/comments '-f' body=hi",
    f'FIELDS=(-f body=hi); {API}/issues/5/comments "${{FIELDS[@]}}"',
    f"{API}/git/refs/heads/main -XPATCH -f sha=1",
    f"# It isn't in GraphQL\n{API}/issues/5/comments \\\n  -F body=@a.md",
    "curl -sX DELETE https://api.github.com/repos/o/r/git/refs/heads/work",
    "wget --post-data=x https://api.github.com/repos/o/r/issues/1/comments",
    "python3 -c \"import requests; requests.post('https://api.github.com/repos/o/r/issues')\"",
    "http POST https://api.github.com/repos/o/r/issues/5/comments body=hi",
    # Blocked on purpose: they only have such words in them.
    "git commit -m 'push the button'",
    "git stash push",
    "gh pr -R o/r list",
    "gh auth status",
    "grep -rn api.github.com scripts",
    "git commit -m 'Block git push'",
    "grep -n 'gh pr merge' a.md",
])
def test_the_guard_blocks(command: str) -> None:
    assert guard("Bash", {"command": command}) == 2


@pytest.mark.parametrize("command", [
    "ls -la",
    "git status",
    "git stash",
    "git fetch origin main",
    "git commit -F message.txt",
    "git config push.default current",
    "gh pr view 5",
    "gh pr list -R o/r --search 'review:none'",
    "gh pr checks 5 --repo o/r",
    "gh pr view 5 && gh run list",
    "ls ~/.config/gh/ x/gh.md",
    "cat notes.gh a.md",
    "gh run list",
    "gh run view 5 --log-failed",
    f"{API}/pulls/5",
    f"{API}/issues/5/comments --jq '.[].body' --paginate",
    f"{API}/issues?state=open -H 'Accept: application/json' | python3 -m json.tool",
    "gh search issues workflow broken",
    "curl -X POST -d x https://example.com",
    f"{API}/pulls/5 > pull-f.json",
    "python3 scripts/cloud_publish.py",
    "python3 scripts/cloud_publish.py --title 'Fix the guide' --body-file body.md",
    "python3 scripts/cloud_publish.py --comment 5 --body-file body.md",
    "pytest scripts/test_cloud_guard.py -q",
    "rm -rf build",
])
def test_the_guard_allows(command: str) -> None:
    assert guard("Bash", {"command": command}) == 0


@pytest.mark.parametrize("tool, code", [
    ("mcp__github__get_issue", 0),
    ("mcp__github__list_pull_requests", 0),
    ("mcp__github__pull_request_read", 0),
    ("mcp__github__create_pull_request", 2),
    ("mcp__github__mark_all_notifications_read", 2),
    ("mcp__github__add_to_list", 2),
    ("mcp__github__merge_pull_request", 2),
    ("mcp__GitHub__something_new", 2),
    ("mcp__calendar__create_event", 0),
])
def test_the_guard_and_github_tools(tool: str, code: int) -> None:
    assert guard(tool, {}) == code


def test_the_guard_blocks_when_it_fails() -> None:
    done = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
    assert done.returncode == 2


@pytest.mark.skipif(os.name == "nt", reason="the hook command needs a POSIX shell")
@pytest.mark.parametrize("switch, command, code", [("1", "git push", 2), ("1", "git status", 0), ("", "git push", 0)])
def test_the_settings_run_the_guard_only_where_it_is_switched_on(switch: str, command: str, code: int) -> None:
    [entry] = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert entry["matcher"] == "Bash|mcp__.*"
    call = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    env = CLEAN_ENV | {"ARS_CLOUD_GUARD": switch, "CLAUDE_PROJECT_DIR": str(ROOT)}
    done = subprocess.run(["sh", "-c", entry["hooks"][0]["command"]], input=call, env=env, capture_output=True, text=True)
    assert done.returncode == code, done.stderr
    assert ("cloud_publish.py" in done.stderr) == (code == 2)


# --- The publish script ---

class Repo:
    def __init__(self, base: Path) -> None:
        self.path, self.remote, self.bin = base / "work", base / "remote.git", base / "bin"
        self.env = CLEAN_ENV | {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PRIVATE_TERMS": "ZebraCorp|Example Private Council\n紫斑馬",
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
        }
        self.path.mkdir()
        self.bin.mkdir()
        (self.bin / "gh").write_text('#!/bin/sh\necho "$@" > "$(dirname "$0")/args"\ncat > "$(dirname "$0")/sent"\n')
        (self.bin / "gh").chmod(0o755)
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True, env=self.env)
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", str(self.remote))
        self.commit("a.md", "old zebracorp example\n")
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "work")

    def git(self, *args: str, check: bool = True, **env: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.path, env=self.env | env, check=check, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(self, name: str, text: str | bytes, message: str = "message", **env: str) -> None:
        (self.path / name).write_bytes(text if isinstance(text, bytes) else text.encode())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, **env)

    def publish(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        done = subprocess.run([sys.executable, str(PUBLISH), *args], cwd=self.path, env=self.env | env, capture_output=True, text=True)
        output = "".join(c for c in (done.stdout + done.stderr).lower() if c.isalnum())
        assert not any(term in output for term in ("zebracorp", "exampleprivatecouncil", "紫斑馬"))
        return done

    def refs(self) -> dict[str, str]:
        lines = subprocess.run(["git", "for-each-ref", "--format=%(refname) %(objectname)"], cwd=self.remote, env=self.env, check=True, capture_output=True, text=True).stdout
        return dict(line.rsplit(" ", 1) for line in lines.split("\n") if line)

    def sent_nothing(self, *args: str, **env: str) -> bool:
        before = self.refs()
        done = self.publish(*args, **env)
        return done.returncode != 0 and self.refs() == before and not (self.bin / "sent").exists()


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    if os.name == "nt":
        pytest.skip("the fake gh needs a POSIX shell")
    return Repo(tmp_path)


def test_a_clean_branch_is_pushed_and_nothing_else(repo: Repo) -> None:
    repo.git("branch", "zebracorp-draft")
    repo.git("tag", "-a", "v1", "-m", "ZebraCorp")
    repo.git("config", "push.followTags", "true")
    repo.commit("b.md", "clean\n")
    done = repo.publish()
    assert done.returncode == 0, done.stderr
    assert set(repo.refs()) == {"refs/heads/main", "refs/heads/work"}
    assert repo.refs()["refs/heads/work"] == repo.git("rev-parse", "HEAD")
    assert not (repo.bin / "sent").exists()


def test_a_pull_request_is_opened_with_the_checked_text(repo: Repo) -> None:
    repo.commit("b.md", "clean\n")
    (repo.path / "body.txt").write_text("It's \"text\" with gh pr merge and $(x)\n", encoding="utf-8")
    done = repo.publish("--title", "Fix it", "--body-file", "body.txt")
    assert done.returncode == 0, done.stderr
    sent = json.loads((repo.bin / "sent").read_text())
    assert sent == {"title": "Fix it", "body": "It's \"text\" with gh pr merge and $(x)\n", "head": "work", "base": "main"}
    assert (repo.bin / "args").read_text() == "api repos/Imbad0202/academic-research-skills/pulls --method POST --input - --jq .html_url\n"


def test_a_comment_is_posted_and_nothing_is_pushed(repo: Repo) -> None:
    repo.commit("b.md", "zebracorp\n")  # A comment does not depend on the branch.
    before = repo.refs()
    (repo.path.parent / "good.md").write_text("Thanks, it's `git push`.\n", encoding="utf-8")
    done = repo.publish("--comment", "5", "--body-file", "../good.md")
    assert done.returncode == 0, done.stderr
    assert json.loads((repo.bin / "sent").read_text()) == {"body": "Thanks, it's `git push`.\n"}
    assert (repo.bin / "args").read_text() == "api repos/Imbad0202/academic-research-skills/issues/5/comments --method POST --input - --jq .html_url\n"
    assert repo.refs() == before


def test_a_comment_with_a_private_term_or_without_a_text_is_not_posted(repo: Repo) -> None:
    (repo.path.parent / "bad.md").write_text("Example Private\nCouncil", encoding="utf-8")
    (repo.path.parent / "good.md").write_text("text", encoding="utf-8")
    assert repo.sent_nothing("--comment", "5", "--body-file", "../bad.md")
    assert repo.sent_nothing("--comment", "5", "--body-file", "../good.md", PRIVATE_TERMS="")
    assert repo.sent_nothing("--comment", "5")
    assert repo.sent_nothing("--comment", "5", "--title", "x", "--body-file", "../good.md")
    assert repo.sent_nothing("--body-file", "../good.md")
    assert repo.sent_nothing("--comment", "5", "--body-file", "../missing.md")


@pytest.mark.parametrize("args", [["--comment", "0"], ["--comment", "x"], ["--title", ""], ["--comment", "5"], ["--title", " "]])
@pytest.mark.parametrize("text", [None, " \n", "text"])
def test_an_incomplete_request_never_falls_back_to_a_push(repo: Repo, args: list[str], text: str | None) -> None:
    repo.commit("b.md", "clean\n")
    if text is not None:
        (repo.path.parent / "body.md").write_text(text, encoding="utf-8")
        args = [*args, "--body-file", "../body.md"]
    if args[:2] == ["--comment", "5"] and text == "text":  # The one complete request here.
        before = repo.refs()
        assert repo.publish(*args).returncode == 0 and repo.refs() == before
    else:
        assert repo.sent_nothing(*args)


@pytest.mark.parametrize("name, text, message, env", [
    ("a.md", "old zebracorp example, ZEBRACORP\n", "m", {}),
    ("b.md", "the Example Private\nCouncil\n", "m", {}),
    ("b.md", "clean\n", "for ZebraCorp", {}),
    ("zebracorp.md", "clean\n", "m", {}),
    ("紫斑馬.md", "", "m", {}),
    ("b.md", "clean\n", "m", {"GIT_COMMITTER_NAME": "ZebraCorp"}),
    ("b.md", "clean\n", "m", {"GIT_AUTHOR_EMAIL": "x@zebracorp.example"}),
    ("b.bin", b"\0\1\2", "m", {}),
    ("example_private-council.md", "clean\n", "m", {}),
    ("b.md", "see example.org/example-private-council\n", "m", {}),
    ("b.md", "紫斑馬\n".encode("big5"), "m", {}),
    (":b.md", "zebracorp\n", "m", {}),
    ("b.md", "ＺｅｂｒａＣｏｒｐ\n", "m", {}),
    ("notes[1]*.md", "zebracorp\n", "m", {}),
])
def test_a_private_term_in_a_commit_stops_everything(repo: Repo, name: str, text: str | bytes, message: str, env: dict) -> None:
    repo.commit(name, text, message, **env)
    assert repo.sent_nothing()


def test_a_term_that_a_later_commit_removes_still_stops(repo: Repo) -> None:
    repo.commit("b.md", "zebracorp\n")
    repo.commit("b.md", "clean\n")
    assert repo.sent_nothing()


def test_a_term_completed_across_two_pushes_stops(repo: Repo) -> None:
    repo.commit("b.md", "Example Private\n")
    assert repo.publish().returncode == 0
    repo.commit("b.md", "Example Private\nCouncil\n")
    assert repo.sent_nothing()


def test_old_public_text_can_stay_move_within_the_file_or_go(repo: Repo) -> None:
    repo.commit("a.md", "new line\nold zebracorp example, edited\n")
    assert repo.publish().returncode == 0
    repo.git("rm", "-q", "a.md")
    repo.git("commit", "-q", "-m", "remove")
    assert repo.publish().returncode == 0


def test_an_old_term_does_not_make_room_for_another(repo: Repo) -> None:
    repo.commit("a.md", "old Example Private Council example\n")
    assert repo.sent_nothing()


def test_a_merge_from_main_is_checked_only_for_what_it_adds(repo: Repo) -> None:
    repo.commit("a.md", "work version\n")
    repo.git("checkout", "-q", "main")
    repo.commit("a.md", "main version of zebracorp example\n")
    repo.commit("c.md", "zebracorp upstream\n")
    repo.commit("c.bin", b"\0upstream")
    repo.git("push", "-q", "origin", "main")
    repo.git("checkout", "-q", "work")
    repo.git("merge", "-q", "main", check=False)
    assert repo.git("rev-parse", "MERGE_HEAD")
    repo.commit("a.md", "both versions of zebracorp example\n", "merge")  # The term is from main.
    assert len(repo.git("rev-parse", "HEAD^@").split()) == 2
    assert repo.publish().returncode == 0
    repo.git("checkout", "-q", "-b", "work2", "HEAD~1")
    repo.git("merge", "-q", "main", check=False)
    repo.commit("a.md", "zebracorp and zebracorp\n", "merge")
    assert len(repo.git("rev-parse", "HEAD^@").split()) == 2
    assert repo.sent_nothing()


def test_a_term_in_the_branch_title_or_body_stops(repo: Repo) -> None:
    repo.commit("b.md", "clean\n")
    (repo.path.parent / "bad.md").write_text("Example Private\nCouncil", encoding="utf-8")
    (repo.path.parent / "good.md").write_text("text", encoding="utf-8")
    assert repo.sent_nothing("--title", "ZebraCorp", "--body-file", "../good.md")
    assert repo.sent_nothing("--title", "x", "--body-file", "../bad.md")
    repo.git("checkout", "-q", "-b", "fix/example-private-council")
    assert repo.sent_nothing()


def test_main_a_detached_head_and_a_bad_setup_stop(repo: Repo) -> None:
    repo.commit("b.md", "clean\n")
    assert repo.sent_nothing(PRIVATE_TERMS=" | \n")
    assert repo.sent_nothing("--title", "x")
    repo.git("checkout", "-q", "--detach")
    assert repo.sent_nothing()
    assert "work branch" in repo.publish().stderr
    repo.git("checkout", "-q", "main")
    repo.commit("b2.md", "clean\n")
    assert repo.sent_nothing()
    repo.git("checkout", "-q", "work")
    repo.git("remote", "set-url", "origin", "../missing.git")
    assert repo.sent_nothing()


def test_only_what_origin_still_has_counts_as_published(repo: Repo) -> None:
    repo.git("update-ref", "-d", "refs/remotes/origin/main")
    repo.commit("b.md", "clean\n")
    assert repo.publish().returncode == 0
    repo.commit("b.md", "zebracorp\n")
    repo.git("update-ref", "refs/remotes/origin/retired", "HEAD")
    repo.git("config", "remote.origin.fetch", "+refs/heads/main:refs/remotes/origin/main")
    assert repo.sent_nothing()


def test_the_branch_name_is_sent_unchanged(repo: Repo) -> None:
    repo.git("checkout", "-q", "-b", "work\u3000")
    repo.commit("b.md", "clean\n")
    assert repo.publish().returncode == 0
    assert set(repo.refs()) == {"refs/heads/main", "refs/heads/work\u3000"}


def test_a_text_that_cannot_be_read_gives_a_plain_message(repo: Repo) -> None:
    repo.commit("b.md", "紫斑馬\n".encode("big5"))
    assert "is not UTF-8" in repo.publish().stderr


def test_a_setting_or_folder_that_changes_the_paths_hides_nothing(repo: Repo) -> None:
    repo.git("config", "diff.relative", "true")
    (repo.path / "sub").mkdir()
    repo.commit("b.md", "zebracorp\n")
    before = repo.refs()
    done = subprocess.run([sys.executable, str(PUBLISH)], cwd=repo.path / "sub", env=repo.env, capture_output=True, text=True)
    assert done.returncode != 0 and repo.refs() == before


def test_a_tag_with_the_name_of_the_branch_changes_nothing(repo: Repo) -> None:
    repo.git("tag", "work")
    repo.git("push", "-q", "origin", "refs/tags/work")
    tag = repo.refs()["refs/tags/work"]
    repo.commit("b.md", "clean\n")
    assert repo.publish().returncode == 0
    assert repo.refs()["refs/heads/work"] == repo.git("rev-parse", "HEAD") != tag
    assert repo.refs()["refs/tags/work"] == tag
    repo.commit("b.md", "zebracorp\n")
    assert repo.sent_nothing()


def test_a_refused_push_opens_no_pull_request(repo: Repo) -> None:
    repo.commit("b.md", "clean\n")
    assert repo.publish().returncode == 0
    repo.git("commit", "-q", "--amend", "-m", "rewritten")
    (repo.path.parent / "good.md").write_text("text", encoding="utf-8")
    assert repo.sent_nothing("--title", "x", "--body-file", "../good.md")
