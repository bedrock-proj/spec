"""The TLS descriptor in the global offset table and the call sequences that use it, with their local-exec relaxation
(U-161, U-283).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from bedrock.assembler import Assembler
from bedrock.assembler.statement import with_length
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.elf.record import WordRecord
from bedrock.elf.relocation import Relocation
from bedrock.elf.statement import Statement


class DescriptorSequence(BaseModel):
    """The descriptor address statement, the call through the descriptor, and the statement that replaces both when the
    linker relaxes the sequence to local-exec. The replacement takes the length of the sequence.
    """

    model_config = ConfigDict(extra="forbid")

    descriptor: Statement
    call: Statement
    relaxed: Statement
    _replacement: Statement | None = PrivateAttr(default=None)

    @property
    def length(self) -> int:
        """The byte length of the sequence."""
        return len(self.descriptor.encoded.data) + len(self.call.encoded.data)

    @property
    def replacement(self) -> Statement:
        """The relaxed statement with the length of the sequence requested."""
        if self._replacement is None:
            raise LoadError(f"{self.relaxed.assembly}: the sequence is not relaxed")
        return self._replacement

    @property
    def descriptor_relocation(self) -> Relocation:
        assert self.descriptor.relocation is not None, "check gives the descriptor statement its relocation"
        return self.descriptor.relocation.target

    @property
    def relaxed_relocation(self) -> Relocation:
        assert self.relaxed.relocation is not None, "check gives the relaxed statement its relocation"
        return self.relaxed.relocation.target

    def check(self, assembler: Assembler, where: str) -> None:
        """Encode the sequence and its replacement. The call has its marker relocation, and the descriptor and the
        replacement have theirs. Needs resolved references.
        """
        for statement in (self.descriptor, self.call, self.relaxed):
            if statement.relocation is None:
                raise LoadError(f"{where}: {statement.assembly} of a descriptor sequence has no relocation")
        self.descriptor.encode(assembler, where)
        self.call.encode(assembler, where)
        replacement = self.relaxed.model_copy(update={"assembly": with_length(self.length, self.relaxed.assembly)})
        replacement.encode(assembler, where)
        self._replacement = replacement


class TlsDescriptor(WordRecord):
    """The TLS descriptor in the GOT, and the call sequences that use it."""

    sequences: tuple[DescriptorSequence, ...] = Field(min_length=1)

    def check(self, assembler: Assembler) -> None:
        """Encode and relax each sequence. Needs resolved references."""
        for sequence in self.sequences:
            sequence.check(assembler, str(self.path))


TLS_DESCRIPTOR: Kind[TlsDescriptor] = Kind(model=TlsDescriptor, file="tlsdesc.yaml", required=True)
