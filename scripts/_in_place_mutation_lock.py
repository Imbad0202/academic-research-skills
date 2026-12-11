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
"""
from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Iterator

from scripts import file_lock

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCK_NAME = "ars-in-place-mutation.lock"

# Long enough for every other locked test in a full run to finish first.
WAIT_SECONDS = 600.0


def _git_dir(repo_root: Path) -> Path:
    dot_git = repo_root / ".git"
    if dot_git.is_file():
        for line in dot_git.read_text(encoding="utf-8").splitlines():
            if line.startswith("gitdir:"):
                return (repo_root / line[len("gitdir:"):].strip()).resolve()
    if dot_git.is_dir():
        return dot_git
    return repo_root


def lock_path(repo_root: Path = REPO_ROOT) -> Path:
    return _git_dir(repo_root) / LOCK_NAME


def _open(repo_root: Path) -> int:
    path = lock_path(repo_root)
    try:
        return os.open(path, os.O_RDWR | os.O_CREAT, 0o666)
    except PermissionError:
        # Another user created the file; a lock needs only a read handle.
        return os.open(path, os.O_RDONLY)


@contextlib.contextmanager
def held(repo_root: Path = REPO_ROOT) -> Iterator[None]:
    """Hold the checkout's lock for the duration of the ``with`` block."""
    fd = _open(repo_root)
    try:
        file_lock.acquire(fd, exclusive=True, timeout=WAIT_SECONDS)
        try:
            yield
        finally:
            file_lock.release(fd)
    finally:
        os.close(fd)


def assert_held(repo_root: Path = REPO_ROOT) -> None:
    """Fail unless the lock is held right now (by this test's fixture)."""
    fd = _open(repo_root)
    try:
        try:
            file_lock.acquire(fd, exclusive=True, timeout=0)
        except file_lock.LockTimeout:
            return
        file_lock.release(fd)
        raise AssertionError(f"{lock_path(repo_root)} is not held")
    finally:
        os.close(fd)
