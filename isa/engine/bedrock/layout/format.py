"""Shared bit-layout Format declarations (D5)."""

from __future__ import annotations

from typing import Self

from pydantic import PrivateAttr, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.prose import ProseRef
from bedrock.layout import LayoutMixin
from bedrock.layout.field import Field


class Format(Entity, LayoutMixin[Field]):
    """Reusable named bit layout shared across registers and control registers (U-069)."""

    control_register_prose: tuple[str, ...] = ()
    _control_register_prose_files: tuple[ProseRef, ...] = PrivateAttr(default=())

    @model_validator(mode="after")
    def _require_layout(self) -> Self:
        if self.layout is None:
            raise ValueError(f"format {self.name!r} must declare a layout")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    @property
    def control_register_prose_files(self) -> tuple[ProseRef, ...]:
        """Resolved prose file references shown when control registers share this format."""
        return self._control_register_prose_files

    def bind_control_register_prose(self, refs: tuple[ProseRef, ...]) -> None:
        """Attach resolved control-register prose file references during ISA loading."""
        self._control_register_prose_files = refs
