from __future__ import annotations

from typing import ClassVar, Self

from pydantic import model_validator

from bedrock.attachment import AttachedFile
from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.entity import Entity
from bedrock.value_table.owner import ValueTableOwnerMixin


class Format(Entity, LayoutMixin[BitField], ValueTableOwnerMixin):
    """A bit layout that several declarations share. Its fields' paths are <format path>#<name>. control_register_prose
    is the prose that the control-register chapter shows once for the control registers that hold the format.
    """

    prose_fields: ClassVar[tuple[str, ...]] = ("prose", "control_register_prose")

    description: str
    control_register_prose: list[AttachedFile] = []

    @model_validator(mode="after")
    def _has_layout(self) -> Self:
        if self.layout is None:
            raise ValueError("a format needs a layout")
        return self
