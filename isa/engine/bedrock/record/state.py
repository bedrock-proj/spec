"""StateRecord: a record of register state that save and restore instructions move."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class StateRecord(DeclarationNode[Unparsed]):
    file_name = "state_record.yaml"


class StateRecords(CollectionNode):
    directory_name = "state_records"
    list_file = "state_record.yaml"
    element = StateRecord
    addressed = True
