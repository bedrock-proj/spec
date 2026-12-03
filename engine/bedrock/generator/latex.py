"""LaTeX text: escaping, link labels and the Jinja environment templates render in."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from jinja2 import Environment, FileSystemLoader, StrictUndefined

_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LABEL = re.compile(r"[^A-Za-z0-9/._:-]")
# Inline math in declaration text: a $...$ span is TeX math and passes through as written.
_MATH = re.compile(r"(\$[^$]+\$)")


def escape(text: object) -> str:
    """Text as LaTeX shows it literally, except inline math, which stays math."""
    parts = _MATH.split(str(text))
    return "".join(
        part if index % 2 else "".join(_SPECIAL.get(char, char) for char in part) for index, part in enumerate(parts)
    )


def code(text: str) -> str:
    """A name that a reader writes as it stands, in the fixed-width face."""
    return rf"\texttt{{{escape(text)}}}"


def label(path: str) -> str:
    """The link label of a declaration path."""
    return "bedrock:" + _LABEL.sub("-", path.replace("#", ":"))


class Adoptable(Protocol):
    """A declaration, or a row of a generated table, that says whether the specification has adopted it yet."""

    @property
    def tbd(self) -> bool: ...


def tbd(item: Adoptable) -> str:
    """The TBD mark after the name of something the specification keeps but has not adopted yet."""
    return r"\BedrockTBD{}" if item.tbd else ""


def environment(directories: Iterable[Path]) -> Environment:
    """Templates use <% %>, << >> and <# #>, so LaTeX braces need no escaping."""
    env = Environment(
        loader=FileSystemLoader([str(directory) for directory in directories]),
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
    )
    env.filters["tex"] = escape
    env.filters["label"] = label
    env.filters["tbd"] = tbd
    return env
