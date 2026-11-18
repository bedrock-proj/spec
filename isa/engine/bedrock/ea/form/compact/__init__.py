from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bedrock.bits import BitPattern
from bedrock.collection.emits_keys import EmittedKey
from bedrock.ea.form import EaForm
from bedrock.key.pattern import Pattern
from bedrock.loader.context import LoadContext
from bedrock.unit.scope import EaCompactPattern
from bedrock.variant import Variant


class Payload(BaseModel):
    """An integer payload appended after the opcode space. A payload name without s in the manual is unsigned."""

    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    signed: bool

    def notation(self, prefix: str) -> str:
        """prefix, the width and s for a signed payload: disp8s, abs64, imm32s."""
        return f"{prefix}{self.bits}{'s' if self.signed else ''}"


class CompactVariant[P: BaseModel](Variant):
    """One compact encoding of the form and the payload of type P it appends, if any."""

    payload: P | None = None


class CompactForm[V: CompactVariant[Any]](EaForm):
    """A form selected by the profile's compact field."""

    variants: list[V] = Field(min_length=1)

    def notations(self) -> list[str]:
        return [self.notation(variant) for variant in self.variants]

    def notation(self, variant: V) -> str:
        """One encoding's assembler notation."""
        raise NotImplementedError

    def bit_patterns(self) -> list[BitPattern]:
        return [variant.encoding for variant in self.variants]

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(EaCompactPattern, parent.path, Pattern(variant.encoding), f"{self.path} {variant.encoding.text}")
            for variant in self.variants
        ]
