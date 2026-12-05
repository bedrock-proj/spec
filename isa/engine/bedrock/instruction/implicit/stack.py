"""Implicit stack record access."""

from __future__ import annotations

from typing import Any, Literal

from bedrock.declaration.reference import Ref
from bedrock.event.frame import Frame
from bedrock.instruction.implicit import Access, ImplicitAccess
from bedrock.record import Record
from bedrock.record.stack import StackRecord


class ImplicitStack(ImplicitAccess):
    """Implicit stack push or pop structured as a `StackRecord`, `Frame`, or `Record`."""

    kind: Literal["stack"] = "stack"
    access: Access
    record: Ref[StackRecord | Frame | Record[Any]]
