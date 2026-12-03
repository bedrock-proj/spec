from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import model_validator

from bedrock.bits import BitPattern, BitPatternField
from bedrock.collection.emits_keys import EmittedKey
from bedrock.ea.address import Address
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import Payload
from bedrock.key.pattern import Pattern
from bedrock.loader.context import LoadContext
from bedrock.statement.spelled import ADDRESS_BITS, EaWriting, Spelled
from bedrock.statement.value import field_integers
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

    def spelled_after(self, writing: EaWriting, displacement: Payload | None) -> list[Spelled]:
        """Each way a line writes the form after an escape whose displacement is displacement (None: no
        displacement).
        """
        values = (
            None
            if displacement is None
            else field_integers(displacement.bits, displacement.signed, ADDRESS_BITS, None, unknown=True)
        )
        writings = self.address.spelled(self.register_fields(), values, writing.scale, (writing.owner,))
        size = self.descriptor_length() + (0 if displacement is None else displacement.bits // 8)
        name = f"{self.name} {'no displacement' if displacement is None else displacement.notation('disp')}"
        return [Spelled(parts, size, name) for parts in writings]

    def descriptor_length(self) -> int:
        return self.encoding.width // 8

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(EaDescriptorPattern, parent.path, Pattern(self.encoding), f"{self.path} {self.encoding.text}")
        ]

    @model_validator(mode="after")
    def _descriptor(self) -> Self:
        if self.encoding.width % 8:
            raise ValueError(f"descriptor {self.encoding.text} is not whole bytes")
        self.address.check_fields(set(self.register_fields()))
        return self
