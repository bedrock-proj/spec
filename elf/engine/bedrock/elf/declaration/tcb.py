"""`tcb.yaml`: the thread control block."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.elf.declaration.table_slot import TableSlotDeclaration


class TcbDeclaration(DirectoryDeclaration):
    """The TCB's alignment and its slots."""

    FILE = "tcb.yaml"

    align: int
    slots: ListCollection[TableSlotDeclaration]
