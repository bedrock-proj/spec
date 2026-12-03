"""An instruction that an ELF ABI declaration writes in assembler notation, and the relocation of its payload (U-162,
U-283). The engine encodes it from the ISA declarations.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from bedrock.elf.relocation import Relocation
from bedrock.errors import LoadError
from bedrock.ref import Ref
from bedrock.statement.assemble import Assembler, Encoded


class Statement(BaseModel):
    """An instruction statement. relocation applies to the payload that the statement names, or marks the
    instruction when the relocation has no field.
    """

    model_config = ConfigDict(extra="forbid")

    assembly: str
    relocation: Ref[Relocation] | None = None

    def encode(self, assembler: Assembler, where: str) -> Encoded:
        """The encoding; the relocation's field is the statement's payload. Each symbol of the statement writes the
        relocation's notation after @, and the width of a numeric field is the width of its payload. Needs resolved
        references.
        """
        relocation = self.relocation.get() if self.relocation is not None else None
        bits = relocation.bits if relocation is not None else 0
        try:
            symbols = assembler.symbols(self.assembly)
            self._check_notations(symbols, relocation, where)
            widths = {symbol: bits for symbol in symbols} if isinstance(bits, int) else {}
            encoded = assembler.assemble(self.assembly, widths)
        except ValueError as error:
            raise LoadError(f"{where}: {error}") from None
        if relocation is None:
            return encoded
        found = [payload.bits for payload in encoded.payloads]
        if relocation.bits == 0 and found:
            raise LoadError(f"{where}: {relocation.name} marks an instruction, but {self.assembly} names a payload")
        if relocation.bits != 0 and found != [relocation.bits]:
            raise LoadError(
                f"{where}: {self.assembly} has no single {relocation.bits}-bit payload for {relocation.name}"
            )
        return encoded

    def _check_notations(self, symbols: frozenset[str], relocation: Relocation | None, where: str) -> None:
        """Each symbol writes the notation of the statement's relocation after @ (Relocations chapter)."""
        for symbol in sorted(symbols):
            notation = symbol.partition("@")[2] or None
            if relocation is None:
                raise LoadError(f"{where}: {self.assembly} writes {symbol}, but it has no relocation")
            if notation != relocation.notation:
                written = f"@{notation}" if notation is not None else "no notation"
                wanted = f"@{relocation.notation}" if relocation.notation is not None else "no notation"
                raise LoadError(
                    f"{where}: {self.assembly} writes {written}, but its relocation {relocation.name} is {wanted}"
                )
