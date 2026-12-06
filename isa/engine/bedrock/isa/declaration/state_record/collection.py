"""`state_record.yaml` in `state_records/`: the list of state records."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.state_record.main import StateRecordDeclaration


class StateRecordCollectionDeclaration(GenericItemCollectionDeclaration[StateRecordDeclaration]):
    """The state records, each read at its directory."""

    FILE = "state_record.yaml"
