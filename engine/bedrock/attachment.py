"""Declarations attached to another: files beside the declaration's own file that the declaration itself names."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import PlainValidator

ATTACHED_FILE = re.compile(r"[a-z0-9_]+")


def _attached_file(value: object) -> str:
    if not isinstance(value, str) or not ATTACHED_FILE.fullmatch(value):
        raise ValueError(f"attached file {value!r} is a name of lowercase letters, digits and underscores")
    return value


AttachedFile = Annotated[str, PlainValidator(_attached_file)]


@dataclass(frozen=True)
class Attachment:
    """<file>.yaml beside the owner's file, a declaration of type model at <owner path>/<its name>; bind keeps it."""

    file: str
    model: type[Any]
    bind: Callable[[Any], None]


class AttachmentOwnerMixin:
    """A declaration that names the declarations attached to it."""

    def attachments(self) -> list[Attachment]:
        return []
