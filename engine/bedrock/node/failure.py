"""A failure that building or checking the specification tree finds in one file."""

from dataclasses import dataclass
from pathlib import Path
from typing import LiteralString


@dataclass(frozen=True, slots=True)
class NodeFailure:
    """A failure of `kind` in `file`: `message` says what fails, and `input` is the value it fails on, such as the
    text of a reference."""

    file: Path
    kind: LiteralString
    message: str
    input: str | None = None
