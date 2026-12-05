"""Instruction condition-flag read/write contracts (`flags`, `fflags`)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.tex_text import TexText
from bedrock.instruction.words import FlagEffect
from bedrock.register import Register


class ConditionRead(BaseModel):
    """Flag read driven by a condition-code operand (`read: {condition: <operand>}`)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    condition: str = Field(min_length=1)


class FlagsEffect(BaseModel):
    """Per-flag write and read declaration for an instruction (U-119, U-183, U-244)."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    write: dict[str, FlagEffect] = Field(min_length=1)
    read: tuple[str, ...] | ConditionRead | None = None
    rules: dict[str, TexText] = Field(default_factory=dict)
    causes: dict[str, TexText] = Field(default_factory=dict)
    source: TexText | None = None

    @model_validator(mode="after")
    def _validate_consistency(self) -> Self:
        if any(effect == FlagEffect.COPIED for effect in self.write.values()) and self.source is None:
            raise ValueError("copied flag effect requires a source description")
        return self

    @property
    def read_names(self) -> tuple[str, ...]:
        """Explicit architectural flag bit names read directly by the instruction."""
        return self.read if isinstance(self.read, tuple) else ()

    @property
    def reads_flags(self) -> bool:
        """True when the instruction reads flags directly or via a condition operand."""
        if self.read is None:
            return False
        return isinstance(self.read, ConditionRead) or bool(self.read)

    @property
    def writes_flags(self) -> bool:
        """True when at least one flag bit is not `unchanged`."""
        return any(effect != FlagEffect.UNCHANGED for effect in self.write.values())

    @property
    def affects_flags(self) -> bool:
        """True when the instruction either reads or modifies any flag bit."""
        return self.reads_flags or self.writes_flags

    def check_against_register(
        self,
        register: Register,
        operand_names: Mapping[str, object],
        where: str,
    ) -> None:
        """Verify all flag names match `register`'s fields and condition reads name an operand."""
        if register.effective_layout is None:
            raise LoadError(f"{where}: flag register {register.path} must declare a field layout")
        known_flags = {fld.identity for fld in register.effective_layout.fields.elements}
        referenced = set(self.write) | set(self.read_names) | set(self.rules) | set(self.causes)
        unknown = sorted(referenced - known_flags)
        if unknown:
            raise LoadError(f"{where}: unknown flag field(s) {unknown} for {register.path}")
        if isinstance(self.read, ConditionRead) and self.read.condition not in operand_names:
            raise LoadError(f"{where}: read.condition {self.read.condition!r} is not a declared operand")
