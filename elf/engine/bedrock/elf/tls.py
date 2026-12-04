"""Thread-local storage: the relocations of each TLS model (U-163), the TLS descriptor with its call sequences and
their local-exec relaxation (U-161, U-283), and the thread control block at the TLS base (U-161, U-235).
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from bedrock.elf.owner import ElfAbi
from bedrock.elf.relocation import Relocation
from bedrock.elf.slot_list import SlotList
from bedrock.elf.statement import Statement
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.statement.assemble import Assembler, Encoded
from bedrock.statement.parse import with_length


class TlsModel(BaseModel):
    """A TLS model by its name in words, and the relocations that implement it."""

    model_config = ConfigDict(extra="forbid")

    name: str
    relocations: list[Ref[Relocation]] = Field(min_length=1)


class TlsModels(Entity):
    description: str
    models: list[TlsModel] = Field(min_length=1)


@dataclass(frozen=True)
class Relaxation:
    """A descriptor sequence and the local-exec statement that replaces it with the same length; statement is that
    statement with its length request.
    """

    descriptor: Encoded
    call: Encoded
    statement: str
    relaxed: Encoded

    @property
    def length(self) -> int:
        return len(self.descriptor.data) + len(self.call.data)


class DescriptorSequence(BaseModel):
    """The descriptor address statement, the call through the descriptor, and the statement that replaces both when
    the linker relaxes the sequence to local-exec. The relaxed statement takes the length of the sequence.
    """

    model_config = ConfigDict(extra="forbid")

    descriptor: Statement
    call: Statement
    relaxed: Statement

    def relax(self, assembler: Assembler, where: str) -> Relaxation:
        """Needs resolved references."""
        descriptor = self.descriptor.encode(assembler, where)
        call = self.call.encode(assembler, where)
        statement = with_length(len(descriptor.data) + len(call.data), self.relaxed.assembly)
        relaxed = self.relaxed.model_copy(update={"assembly": statement}).encode(assembler, where)
        return Relaxation(descriptor, call, statement, relaxed)


class TlsDescriptor(SlotList):
    """The TLS descriptor in the GOT, and the call sequences that use it."""

    sequences: list[DescriptorSequence] = Field(min_length=1)


class TlsDescriptorKind(DeclarationKind[ElfAbi, TlsDescriptor]):
    def check(self, context: LoadContext, owner: ElfAbi, descriptor: TlsDescriptor) -> None:
        for sequence in descriptor.sequences:
            sequence.relax(owner.assembler, descriptor.path)
            if sequence.call.relocation is None:
                raise LoadError(f"{descriptor.path}: the call of a descriptor sequence has its marker relocation")


class ThreadControlBlock(SlotList):
    """The thread control block at offset 0 of the TLS segment. The TLS block of the executable follows it."""


TLS_MODELS = DeclarationKind("tls", "tls.yaml", TlsModels)
TLS_DESCRIPTOR = TlsDescriptorKind("tlsdesc", "tlsdesc.yaml", TlsDescriptor)
TCB = DeclarationKind("tcb", "tcb.yaml", ThreadControlBlock)
