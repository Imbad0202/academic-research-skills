"""One lock for the tests that edit tracked files in place (#1248).

Three test files check a lint by editing a tracked file in the working
tree, running the lint, and writing the saved bytes back:

* ``scripts/test_check_v3_6_8_pattern_protection.py``
* ``scripts/test_check_v3_6_8_audit_scope_block.py``
* ``scripts/test_check_v3_6_8_cite_provenance_pipeline.py``

Run serially, that is safe.  Run in parallel (``pytest -n auto`` with
pytest-xdist, or two pytest processes on one checkout), one test can save
another test's edit as its "original" and write it back last, which leaves
the tree modified, and a test that only reads the file can see another
test's edit.

Each of those files takes this lock around every test, so at most one of
their tests runs at a time per checkout, in any process.  The lock file
lives in the checkout's own git directory (``.git``, or the directory a
linked worktree's ``.git`` file names), so every process and user that
works on the checkout finds the same file whatever its temp directory, two
checkouts do not wait for each other, and nothing is added to the working
tree.  A checkout without ``.git`` keeps the lock file at its root.  Tests
in other files do not take the lock.

Scope: one user running the suite on one checkout, with a umask that leaves
the owner able to read and write the files they create.  Not covered: several
accounts sharing a checkout (the lock file gets the creator's umask), a
read-only git directory before the lock file exists, a linked worktree whose
path contains a newline, a process forked while it holds the lock, and a
worker killed mid-test, which can still leave its edit behind.
"""
from __future__ import annotations

import contextlib
import errno
import os
from pathlib import Path
from typing import Iterator

from scripts import file_lock

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCK_NAME = "ars-in-place-mutation.lock"

# Checkouts whose lock this process holds through held().
_held_here: set[Path] = set()

# Long enough for every other locked test in a full run to finish first.
WAIT_SECONDS = 600.0


def _git_dir(repo_root: Path) -> Path:
    dot_git = repo_root / ".git"
    if dot_git.is_file():
        # Byte-exact: keep any character of the path, end only at the newline.
        first = dot_git.read_bytes().split(b"\n", 1)[0].rstrip(b"\r")
        if first.startswith(b"gitdir: "):
            return (repo_root / os.fsdecode(first[len(b"gitdir: "):])).resolve()
    if dot_git.is_dir():
        return dot_git
    return repo_root


def lock_path(repo_root: Path = REPO_ROOT) -> Path:
    return _git_dir(Path(repo_root).resolve()) / LOCK_NAME


def _open(path: Path) -> int:
    try:
        return os.open(path, os.O_RDWR | os.O_CREAT, 0o666)
    except OSError as exc:
        # Another user's file or a read-only git directory: an existing lock
        # file needs only a read handle.
        if exc.errno not in (errno.EACCES, errno.EPERM, errno.EROFS):
            raise
        return os.open(path, os.O_RDONLY)


@contextlib.contextmanager
def held(repo_root: Path = REPO_ROOT) -> Iterator[None]:
    """Hold the checkout's lock for the duration of the ``with`` block."""
    key = lock_path(repo_root)
    fd = _open(key)
    try:
        file_lock.acquire(fd, exclusive=True, timeout=WAIT_SECONDS)
        _held_here.add(key)
        try:
            yield
        finally:
            _held_here.discard(key)
            file_lock.release(fd)
    finally:
        os.close(fd)


def assert_held(repo_root: Path = REPO_ROOT) -> None:
    """Fail unless this process holds the lock through held() right now.

    Checking only that the lock is taken would pass while another process
    holds it, so the check is on this process's own held() block.
    """
    if lock_path(repo_root) not in _held_here:
        raise AssertionError(f"{lock_path(repo_root)} is not held by this process")
