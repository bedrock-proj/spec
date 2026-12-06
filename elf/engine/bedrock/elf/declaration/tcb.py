"""`tcb.yaml`: the thread control block."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.table_slot import TableSlotDeclaration


class TcbDeclaration(Declaration):
    """The TCB's alignment and its slots."""

    align: int
    slots: Sequence[TableSlotDeclaration]
