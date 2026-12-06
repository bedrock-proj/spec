"""`stack_record.yaml` in `stack_records/`: the list of stack records."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.stack_record.main import StackRecordDeclaration


class StackRecordCollectionDeclaration(GenericItemCollectionDeclaration[StackRecordDeclaration]):
    """The stack records, each read at its directory."""

    FILE = "stack_record.yaml"
