"""`tcb.yaml`: the thread control block."""

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.table_slot import TableSlotDeclaration


class TcbDeclaration(Declaration):
    """The TCB's alignment and its slots."""

    align: int
    slots: ListCollection[TableSlotDeclaration]
