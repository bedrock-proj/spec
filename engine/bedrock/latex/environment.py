"""Jinja2 environment and pylatexenc escaping rules for LaTeX generation (D8, D16, Contract 2)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from pathlib import Path as FsPath

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from pylatexenc.latexencode._unicode_to_latex_encoder import (
    RULE_DICT,
    UnicodeToLatexConversionRule,
    UnicodeToLatexEncoder,
)

from bedrock.declaration.path import Path
from bedrock.declaration.tex_text import TexText
from bedrock.latex.anchor import anchor

_INLINE_MATH_RE = re.compile(r"(\$[^$]+\$)")

_ASCII_SYMBOL_RULE = UnicodeToLatexConversionRule(
    rule_type=RULE_DICT,
    rule={
        ord('"'): r"\textquotedbl{}",
        ord("<"): r"\textless{}",
        ord(">"): r"\textgreater{}",
    },
)
_ENCODER = UnicodeToLatexEncoder(
    conversion_rules=[_ASCII_SYMBOL_RULE, "defaults"],
    unknown_char_policy="keep",
)


def escape_text(value: str) -> Markup:
    """Escape a plain string completely for LaTeX and wrap as `Markup`."""
    return Markup(_ENCODER.unicode_to_latex(value))


def escape_tex_text(value: TexText) -> Markup:
    """Escape a `TexText` string outside `$...$` inline math spans and return `Markup`."""
    parts = _INLINE_MATH_RE.split(str(value))
    escaped = "".join(part if index % 2 == 1 else _ENCODER.unicode_to_latex(part) for index, part in enumerate(parts))
    return Markup(escaped)


def _finalize(value: object) -> object:
    if isinstance(value, Markup):
        return value
    if value is None:
        raise TypeError("Cannot render None into a LaTeX template")
    if isinstance(value, TexText):
        return escape_tex_text(value)
    return escape_text(str(value))


class _LatexEnvironment(Environment):
    """Jinja2 `Environment` preserving `Markup` across concatenated macro fragments."""

    def concat(self, value: Iterable[str]) -> str:
        return Markup("".join(value))


def _anchor_filter(value: Path | str) -> Markup:
    return Markup(anchor(value))


def latex_environment(search_paths: Sequence[FsPath] = ()) -> Environment:
    """Build the Jinja2 `Environment` configured for LaTeX templates (Contract 2)."""
    loader = FileSystemLoader([str(path) for path in search_paths]) if search_paths else None
    env = _LatexEnvironment(
        loader=loader,
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
        autoescape=False,
        finalize=_finalize,
    )
    env.filters["anchor"] = _anchor_filter
    return env
