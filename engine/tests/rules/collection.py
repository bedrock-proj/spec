"""Verify that pytest collects every test module: none sits beside a directory of its own name."""

from __future__ import annotations

import tomllib
from pathlib import Path

SPEC_ROOT = Path(__file__).resolve().parents[3]


def test_no_test_module_beside_a_directory_of_its_name() -> None:
    # pytest does not collect `x.py` beside a directory `x/` that has no `__init__.py`, and says nothing. A package's
    # tests go in its directory's `__init__.py` (D14).
    testpaths = tomllib.loads((SPEC_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"][
        "ini_options"
    ]["testpaths"]
    hidden = sorted(
        module.relative_to(SPEC_ROOT).as_posix()
        for root in testpaths
        for module in (SPEC_ROOT / root).rglob("*.py")
        if module.name != "__init__.py" and module.with_suffix("").is_dir()
    )
    assert not hidden, f"Test modules that pytest does not collect: {hidden}"
