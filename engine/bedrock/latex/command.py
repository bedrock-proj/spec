"""Shared CLI arguments, chapter selection, and whole or preview build for specification document builders (D2)."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path as FsPath

from bedrock.chapter import Chapter
from bedrock.declaration.error import LoadError
from bedrock.latex.build import build, preview


def add_document_arguments(parser: argparse.ArgumentParser) -> None:
    """Register positional specification/output directories and `--chapter` filter flags."""
    parser.add_argument("spec_root", type=FsPath, help="Path to the specification root directory")
    parser.add_argument("output_dir", type=FsPath, help="Directory for generated LaTeX and PDF output")
    parser.add_argument(
        "--chapter",
        dest="chapters",
        action="append",
        default=[],
        help="Build only the named chapter directory or relative chapter path (repeatable preview filter)",
    )


def build_document(main_tex: FsPath, style: FsPath, *filters: Sequence[str]) -> FsPath:
    """Build the whole document, or preview it in one LaTeX run when any filter selects only a part of it."""
    return (preview if any(filters) else build)(main_tex, style)


def select_chapters(
    chapters: Sequence[Chapter],
    names: Sequence[str],
    *,
    root: FsPath | None = None,
) -> tuple[Chapter, ...]:
    """Select requested chapters by slug or directory path while preserving document order."""
    if not names:
        return tuple(chapters)

    selected_indices: set[int] = set()
    for name in names:
        matches: list[int] = []
        for index, chapter in enumerate(chapters):
            parent = chapter.file.parent
            rel_parent = (
                parent.relative_to(root).as_posix() if root is not None and parent.is_relative_to(root) else None
            )
            if name == chapter.slug or name == parent.as_posix() or (rel_parent is not None and name == rel_parent):
                matches.append(index)
        if not matches:
            available = ", ".join(chapter.slug for chapter in chapters)
            raise LoadError(f"no chapter {name!r}; available chapters: {available}")
        if len(matches) > 1:
            candidates = ", ".join(chapters[idx].file.parent.as_posix() for idx in matches)
            raise LoadError(f"ambiguous chapter {name!r}: matches {candidates}; specify directory path")
        selected_indices.add(matches[0])

    return tuple(chapter for index, chapter in enumerate(chapters) if index in selected_indices)
