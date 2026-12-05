"""LoadError: the problems that one stage of loading found in the declarations."""

import pathlib
from dataclasses import dataclass

from bedrock.declaration.path import Path


@dataclass(frozen=True)
class Problem:
    path: Path
    """The declaration that has the problem."""
    files: tuple[pathlib.Path, ...]
    """The files that declare it."""
    message: str


class LoadError(Exception):
    def __init__(self, stage: str, problems: tuple[Problem, ...]) -> None:
        self.stage = stage
        """`"parse"`, `"resolve"` or `"check"`."""
        self.problems = problems
        lines = [f"{stage} found {len(problems)} problems"]
        lines.extend(f"{p.path} ({', '.join(str(f) for f in p.files)}): {p.message}" for p in problems)
        super().__init__("\n".join(lines))
