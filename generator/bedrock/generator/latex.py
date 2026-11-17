"""LaTeX text: escaping, link labels and the Jinja environment templates render in."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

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


def escape(text: object) -> str:
    """Text as LaTeX shows it literally."""
    return "".join(_SPECIAL.get(char, char) for char in str(text))


def label(path: str) -> str:
    """The link label of a declaration path."""
    return "bedrock:" + _LABEL.sub("-", path.replace("#", ":"))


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
    return env
