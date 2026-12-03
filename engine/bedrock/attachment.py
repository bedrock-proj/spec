"""Declarations attached to another: files beside the declaration's own file that the declaration itself names."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import PlainValidator

from bedrock.path import is_directory_name


def _attached_file(value: object) -> str:
    if not isinstance(value, str) or not is_directory_name(value):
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
        """The files to read and where each declaration read from them is kept."""
        return []

    def attached(self) -> list[Any]:
        """The declarations read from the files that attachments names, once they are read."""
        return []
