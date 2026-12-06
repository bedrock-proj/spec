"""The errors that the declarations cause: a stage's `LoadError` and the lookup errors a path or a reference raises."""

import pathlib
from dataclasses import dataclass, field
from typing import Literal

from bedrock.declaration.path import Path

type Stage = Literal["place", "parse", "resolve", "check"]


class NotFound(LookupError):
    """A path names no node, or names more than one."""


class ReferenceKindError(TypeError):
    """A reference names a node, or a member, of a kind that its type does not list."""


@dataclass(frozen=True)
class Problem:
    """One error that one declaration caused in a stage of loading."""

    path: Path
    """The declaration that has the problem."""
    files: tuple[pathlib.Path, ...]
    """The files that declare it."""
    message: str
    error: Exception = field(compare=False, repr=False)
    """The exception that the stage caught, which keeps its traceback."""


class LoadError(Exception):
    """The problems that one stage of loading found. The stage after it does not run.

    The error is raised from the first problem's exception, so its traceback follows the message."""

    def __init__(self, stage: Stage, problems: tuple[Problem, ...]) -> None:
        self.stage: Stage = stage
        self.problems = problems
        count = "1 problem" if len(problems) == 1 else f"{len(problems)} problems"
        lines = [f"{stage} found {count}"]
        lines.extend(f"{p.path}{_list_files(p.files)}: {p.message}" for p in problems)
        super().__init__("\n".join(lines))


def _list_files(files: tuple[pathlib.Path, ...]) -> str:
    return f" ({', '.join(str(file) for file in files)})" if files else ""
