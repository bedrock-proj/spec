from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import model_validator

from bedrock.bits import BYTE, BitPattern, BitPatternField
from bedrock.bits.key import Pattern
from bedrock.collection.emits_keys import EmittedKey
from bedrock.ea.address import Address
from bedrock.ea.form import EaForm
from bedrock.loader.context import LoadContext
from bedrock.unit.scope import EaDescriptorPattern


class ExtendedForm(EaForm):
    """An extended descriptor form. Its length is the descriptor length; the escape decides the displacement."""

    kind: Literal["extended"]
    encoding: BitPatternField
    address: Address

    def bit_patterns(self) -> list[BitPattern]:
        return [self.encoding]

    def memory_address(self) -> Address:
        return self.address

    def notations(self) -> list[str]:
        """The displacement is the one the EXT escape selects."""
        return [self.address.notation(self.register_fields(), "displacement")]

    def descriptor_length(self) -> int:
        return self.encoding.width // BYTE

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(EaDescriptorPattern, parent.path, Pattern(self.encoding), f"{self.path} {self.encoding.text}")
        ]

    @model_validator(mode="after")
    def _descriptor(self) -> Self:
        if self.encoding.width % BYTE:
            raise ValueError(f"descriptor {self.encoding.text} is not whole bytes")
        self.address.check_fields(set(self.register_fields()))
        return self
