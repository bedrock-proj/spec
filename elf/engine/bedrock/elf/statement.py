"""An instruction that an ELF ABI declaration writes in assembler notation, and the relocation of its payload (U-162,
U-283). The engine encodes it from the ISA declarations.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from bedrock.elf.relocation import Relocation
from bedrock.errors import LoadError
from bedrock.instruction.assemble import Encoded, assemble
from bedrock.loader.registry import Registry
from bedrock.ref import Ref


class Statement(BaseModel):
    """An instruction statement. relocation applies to the payload that the statement names, or marks the
    instruction when the relocation has no field.
    """

    model_config = ConfigDict(extra="forbid")

    assembly: str
    relocation: Ref[Relocation] | None = None

    def encode(self, registry: Registry, where: str) -> Encoded:
        """The encoding; the relocation's field is the statement's payload. Needs resolved references."""
        try:
            encoded = assemble(registry, self.assembly)
        except ValueError as error:
            raise LoadError(f"{where}: {error}") from None
        if self.relocation is None:
            return encoded
        relocation = self.relocation.get()
        widths = [payload.bits for payload in encoded.payloads]
        if relocation.bits == 0 and widths:
            raise LoadError(f"{where}: {relocation.name} marks an instruction, but {self.assembly} names a payload")
        if relocation.bits != 0 and widths != [relocation.bits]:
            raise LoadError(
                f"{where}: {self.assembly} has no single {relocation.bits}-bit payload for {relocation.name}"
            )
        return encoded
