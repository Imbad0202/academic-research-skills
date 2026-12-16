"""Regression tests for README install-method parity with docs/SETUP.md (#1285).

The "full guide" bullet in each README must name the same installation methods
as docs/SETUP.md, Claude Cowork included, using the SETUP numbering.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SETUP_EN = ROOT / "docs" / "SETUP.md"
SETUP_ZH_TW = ROOT / "docs" / "SETUP.zh-TW.md"

README_FILES = [
    "README.md",
    "README.es-ES.md",
    "README.ja-JP.md",
    "README.ko-KR.md",
    "README.pt-BR.md",
    "README.zh-CN.md",
    "README.zh-TW.md",
]

ZH_TW_NUMERALS = ["零", "一", "二", "三", "四", "五"]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _setup_method_numbers(path: Path, pattern: str) -> list[int]:
    return sorted(
        int(m.group(1))
        for m in re.finditer(pattern, _read(path), flags=re.MULTILINE)
    )


def _setup_bullet(readme_text: str) -> str:
    """Return the README line that summarises the SETUP guide."""
    for line in readme_text.splitlines():
        if "ARS_CROSS_MODEL" in line and "SETUP" in line and "Pandoc" in line:
            return line
    raise AssertionError("README has no SETUP summary bullet")


class ReadmeInstallMethodTests(unittest.TestCase):

    def test_setup_has_top_level_methods_zero_to_five(self) -> None:
        en = _setup_method_numbers(SETUP_EN, r"^### Method (\d+):")
        self.assertEqual(en, [0, 1, 2, 3, 4, 5])
        zh_numerals = re.findall(r"^### 方法(.)：", _read(SETUP_ZH_TW), flags=re.MULTILINE)
        self.assertEqual(zh_numerals, ["零", "一", "二", "三", "四", "五"])

    def test_every_readme_names_every_setup_method(self) -> None:
        for name in README_FILES:
            with self.subTest(readme=name):
                bullet = _setup_bullet(_read(ROOT / name))
                for n in range(6):
                    if name == "README.zh-TW.md":
                        token = f"方法{ZH_TW_NUMERALS[n]}"
                    else:
                        token = f"Method {n}"
                    self.assertIn(token, bullet, msg=f"{name} does not name {token}")

    def test_every_readme_names_cowork_as_method_three(self) -> None:
        for name in README_FILES:
            with self.subTest(readme=name):
                bullet = _setup_bullet(_read(ROOT / name))
                if name == "README.zh-TW.md":
                    pattern = r"方法三\s*Claude Cowork"
                else:
                    pattern = r"Method 3\s*Claude Cowork"
                self.assertRegex(bullet, pattern)

    def test_no_readme_keeps_the_old_five_method_count(self) -> None:
        stale = ("five installation methods", "cinco métodos de instalación",
                 "5 つのインストール方法", "다섯 가지 설치 방법", "五种安装方式",
                 "五種安裝方式")
        for name in README_FILES:
            with self.subTest(readme=name):
                bullet = _setup_bullet(_read(ROOT / name))
                for phrase in stale:
                    self.assertNotIn(phrase, bullet)
                self.assertNotIn("cinco métodos de instalação", bullet)


if __name__ == "__main__":
    unittest.main()
