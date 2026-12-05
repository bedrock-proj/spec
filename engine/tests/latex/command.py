"""Unit tests for shared document CLI arguments and chapter selection."""

from __future__ import annotations

import argparse
from pathlib import Path as FsPath

import pytest

from bedrock.chapter import Chapter
from bedrock.declaration.error import LoadError
from bedrock.latex.command import add_document_arguments, select_chapters


def test_document_arguments_take_directories_and_repeated_chapters(tmp_path: FsPath) -> None:
    parser = argparse.ArgumentParser()
    add_document_arguments(parser)

    full = parser.parse_args([str(tmp_path), str(tmp_path / "out")])
    assert full.spec_root == tmp_path
    assert full.output_dir == tmp_path / "out"
    assert full.chapters == []

    partial = parser.parse_args([str(tmp_path), str(tmp_path / "out"), "--chapter", "events", "--chapter", "cpuid"])
    assert partial.chapters == ["events", "cpuid"]


def test_select_chapters_matches_slug_or_path_and_rejects_unknown_or_ambiguous(tmp_path: FsPath) -> None:
    base_overview = tmp_path / "isa/chapters/overview/chapter.tex"
    fp_overview = tmp_path / "isa/extensions/fp/chapters/overview/chapter.tex"
    events = tmp_path / "isa/chapters/events/chapter.tex"
    chapters = (
        Chapter(name="overview", slug="overview", file=base_overview),
        Chapter(name="events", slug="events", file=events),
        Chapter(name="overview", slug="overview", file=fp_overview),
    )

    assert select_chapters(chapters, (), root=tmp_path) == chapters
    assert select_chapters(chapters, ("events", "isa/extensions/fp/chapters/overview"), root=tmp_path) == (
        chapters[1],
        chapters[2],
    )

    with pytest.raises(LoadError, match="ambiguous chapter"):
        select_chapters(chapters, ("overview",), root=tmp_path)

    with pytest.raises(LoadError, match="no chapter"):
        select_chapters(chapters, ("missing",), root=tmp_path)
