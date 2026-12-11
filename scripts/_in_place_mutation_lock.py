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
lives in the system temp directory and is named by a hash of the checkout
path, so two checkouts do not wait for each other.  Tests in other files
do not take the lock.
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import tempfile
from pathlib import Path
from typing import Iterator

from scripts import file_lock

REPO_ROOT = Path(__file__).resolve().parent.parent

# Long enough for every other locked test in a full run to finish first.
WAIT_SECONDS = 600.0


def lock_path(repo_root: Path = REPO_ROOT) -> Path:
    digest = hashlib.sha256(str(repo_root).encode("utf-8")).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"ars-in-place-mutation-{digest}.lock"


@contextlib.contextmanager
def held(repo_root: Path = REPO_ROOT) -> Iterator[None]:
    """Hold the checkout's lock for the duration of the ``with`` block."""
    fd = os.open(lock_path(repo_root), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        file_lock.acquire(fd, exclusive=True, timeout=WAIT_SECONDS)
        try:
            yield
        finally:
            file_lock.release(fd)
    finally:
        os.close(fd)
