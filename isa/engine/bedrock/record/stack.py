"""StackRecord: a record that an instruction pushes to or pops from the stack."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class StackRecord(DeclarationNode[Unparsed]):
    file_name = "stack_record.yaml"


class StackRecords(CollectionNode):
    directory_name = "stack_records"
    list_file = "stack_record.yaml"
    element = StackRecord
    addressed = True
