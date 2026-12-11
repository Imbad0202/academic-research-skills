"""Tests for scripts/_in_place_mutation_lock.py (#1248)."""
from __future__ import annotations

import errno
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import _in_place_mutation_lock as lock
from scripts import file_lock


def _checkout(tmp_path: Path, name: str = "checkout") -> Path:
    root = tmp_path / name
    (root / ".git").mkdir(parents=True)
    return root


def _try_take(path: Path) -> bool:
    """Return True if a second descriptor can take the lock right now."""
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            file_lock.acquire(fd, exclusive=True, timeout=0)
        except file_lock.LockTimeout:
            return False
        file_lock.release(fd)
        return True
    finally:
        os.close(fd)


def test_lock_file_is_in_the_git_directory(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    assert lock.lock_path(root) == root / ".git" / lock.LOCK_NAME


def test_linked_worktree_uses_the_directory_its_git_file_names(tmp_path: Path) -> None:
    gitdir = tmp_path / "main" / ".git" / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    root = tmp_path / "wt"
    root.mkdir()
    (root / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    assert lock.lock_path(root) == gitdir.resolve() / lock.LOCK_NAME


def test_git_file_path_keeps_trailing_spaces(tmp_path: Path) -> None:
    gitdir = tmp_path / "admin dir "
    gitdir.mkdir()
    root = tmp_path / "wt"
    root.mkdir()
    (root / ".git").write_bytes(b"gitdir: " + os.fsencode(gitdir) + b"\r\n")
    assert lock.lock_path(root) == gitdir.resolve() / lock.LOCK_NAME


def test_read_only_git_directory_falls_back_to_a_read_handle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _checkout(tmp_path)
    lock.lock_path(root).touch()
    real_open = os.open

    def fake_open(path, flags, *args):
        if flags & os.O_RDWR:
            raise OSError(errno.EROFS, "read-only file system")
        return real_open(path, flags, *args)

    monkeypatch.setattr(lock.os, "open", fake_open)
    with lock.held(root):
        lock.assert_held(root)


@pytest.mark.skipif(not hasattr(os, "fchmod"), reason="no os.fchmod on this platform")
def test_lock_file_is_readable_by_others_under_a_strict_umask(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    old = os.umask(0o077)
    try:
        with lock.held(root):
            pass
    finally:
        os.umask(old)
    assert lock.lock_path(root).stat().st_mode & 0o044 == 0o044


def test_other_open_errors_are_not_swallowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _checkout(tmp_path)

    def fake_open(path, flags, *args):
        raise OSError(errno.ENOSPC, "no space")

    monkeypatch.setattr(lock.os, "open", fake_open)
    with pytest.raises(OSError):
        with lock.held(root):
            pass


def test_assert_held_fails_when_only_another_process_holds_the_lock(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    repo = Path(__file__).resolve().parent.parent
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys, time\n"
         "from pathlib import Path\n"
         "from scripts import _in_place_mutation_lock as lock\n"
         "with lock.held(Path(sys.argv[1])):\n"
         "    print('held', flush=True)\n"
         "    sys.stdin.readline()\n",
         str(root)],
        cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        assert not _try_take(lock.lock_path(root))
        with pytest.raises(AssertionError):
            lock.assert_held(root)
    finally:
        holder.communicate("\n", timeout=30)
    assert holder.returncode == 0


def test_checkout_without_git_keeps_the_lock_at_its_root(tmp_path: Path) -> None:
    assert lock.lock_path(tmp_path) == tmp_path / lock.LOCK_NAME


def test_lock_is_held_inside_and_free_after(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    with lock.held(root):
        assert not _try_take(lock.lock_path(root))
        lock.assert_held(root)
    assert _try_take(lock.lock_path(root))
    with pytest.raises(AssertionError):
        lock.assert_held(root)


def test_lock_is_released_when_the_block_raises(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    with pytest.raises(RuntimeError):
        with lock.held(root):
            raise RuntimeError("test body failed")
    assert _try_take(lock.lock_path(root))


def test_each_checkout_has_its_own_lock(tmp_path: Path) -> None:
    a, b = _checkout(tmp_path, "a"), _checkout(tmp_path, "b")
    with lock.held(a):
        assert _try_take(lock.lock_path(b))
