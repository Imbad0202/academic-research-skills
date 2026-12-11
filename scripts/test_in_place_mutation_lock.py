"""Tests for scripts/_in_place_mutation_lock.py (#1248)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from scripts import _in_place_mutation_lock as lock
from scripts import file_lock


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


def test_lock_is_held_inside_and_free_after(tmp_path: Path) -> None:
    root = tmp_path / "checkout"
    path = lock.lock_path(root)
    with lock.held(root):
        assert not _try_take(path)
    assert _try_take(path)


def test_lock_is_released_when_the_block_raises(tmp_path: Path) -> None:
    root = tmp_path / "checkout"
    with pytest.raises(RuntimeError):
        with lock.held(root):
            raise RuntimeError("test body failed")
    assert _try_take(lock.lock_path(root))


def test_each_checkout_has_its_own_lock(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    assert lock.lock_path(a) != lock.lock_path(b)
    with lock.held(a):
        assert _try_take(lock.lock_path(b))


def test_three_in_place_test_files_take_the_lock() -> None:
    scripts = Path(__file__).resolve().parent
    for name in (
        "test_check_v3_6_8_pattern_protection.py",
        "test_check_v3_6_8_audit_scope_block.py",
        "test_check_v3_6_8_cite_provenance_pipeline.py",
    ):
        text = (scripts / name).read_text(encoding="utf-8")
        assert "@pytest.fixture(autouse=True)" in text, name
        assert "_in_place_mutation_lock.held()" in text, name
