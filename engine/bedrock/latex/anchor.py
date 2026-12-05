"""LaTeX anchor label formatting for declaration paths."""

from __future__ import annotations

import re

from bedrock.declaration.path import Path

_INVALID_LABEL_RE = re.compile(r"[^A-Za-z0-9/._:-]")


def anchor(path: Path | str) -> str:
    """Return the normalized LaTeX anchor label (`bedrock:...`) for a declaration path."""
    normalized = str(path).replace("#", ":")
    return "bedrock:" + _INVALID_LABEL_RE.sub("-", normalized)
