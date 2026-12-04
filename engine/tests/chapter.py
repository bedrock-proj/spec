"""Unit tests for loading real specification chapters and missing-file errors."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.chapter import load_chapters
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path

SPEC_ROOT = FsPath(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("directory", "owner", "first_slug"),
    [
        ("isa", "isa", "overview"),
        ("elf", "elf", "scope"),
        ("c/abi", "c/abi", "scope"),
    ],
)
def test_load_real_chapters(directory: str, owner: str, first_slug: str) -> None:
    chapters = load_chapters(SPEC_ROOT, directory, Path.parse(owner))
    assert len(chapters) > 0
    assert chapters[0].slug == first_slug
    assert chapters[0].text().strip() != ""


def test_missing_chapter_tex_raises(tmp_path: FsPath) -> None:
    (tmp_path / "isa/chapters").mkdir(parents=True)
    (tmp_path / "isa/chapters/chapter.yaml").write_text("- missing_chap\n", encoding="utf-8")

    with pytest.raises(LoadError, match="does not exist"):
        load_chapters(tmp_path, "isa", Path.parse("isa"))
