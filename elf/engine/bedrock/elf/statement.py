"""An instruction that an ELF ABI declaration writes in assembler notation, and the relocation of its payload (U-162,
U-283). The ISA assembler encodes it from the ISA declarations while the ELF ABI loads.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, PrivateAttr

from bedrock.assembler import Assembler, Encoded
from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.elf.relocation import Relocation


class Statement(BaseModel):
    """An instruction statement. relocation applies to the payload that the statement names, or marks the instruction
    when the relocation has no field.
    """

    model_config = ConfigDict(extra="forbid")

    assembly: str
    relocation: Ref[Relocation] | None = None
    _encoded: Encoded | None = PrivateAttr(default=None)

    @property
    def encoded(self) -> Encoded:
        """The encoding that encode made."""
        if self._encoded is None:
            raise LoadError(f"{self.assembly}: the statement is not encoded")
        return self._encoded

    def encode(self, assembler: Assembler, where: str) -> Encoded:
        """Encode the statement: each symbol writes the notation of the relocation after @, and the payload of a
        symbol has the width of the relocation's field. Needs resolved references.
        """
        relocation = self.relocation.target if self.relocation is not None else None
        try:
            symbols = assembler.symbol_refs(self.assembly)
            for symbol in sorted(symbols, key=lambda symbol: symbol.raw):
                self._check_notation(symbol.raw, symbol.relocation, relocation, where)
            bits = relocation.bits if relocation is not None else 0
            widths = {symbol.raw: bits for symbol in symbols} if isinstance(bits, int) else {}
            encoded = assembler.assemble(self.assembly, widths)
        except ValueError as error:
            raise LoadError(f"{where}: {error}") from None
        if relocation is not None:
            found = [payload.bits for payload in encoded.payloads]
            if relocation.bits == 0 and found:
                raise LoadError(f"{where}: {relocation.name} marks an instruction, but {self.assembly} names a payload")
            if relocation.bits != 0 and found != [relocation.bits]:
                raise LoadError(
                    f"{where}: {self.assembly} has no single {relocation.bits}-bit payload for {relocation.name}"
                )
        self._encoded = encoded
        return encoded

    def _check_notation(self, raw: str, notation: str | None, relocation: Relocation | None, where: str) -> None:
        """A symbol writes the notation of the statement's relocation after @ (Relocations chapter)."""
        if relocation is None:
            raise LoadError(f"{where}: {self.assembly} writes {raw}, but it has no relocation")
        if notation != relocation.notation:
            written = f"@{notation}" if notation is not None else "no notation"
            wanted = f"@{relocation.notation}" if relocation.notation is not None else "no notation"
            raise LoadError(
                f"{where}: {self.assembly} writes {written}, but its relocation {relocation.name} is {wanted}"
            )
