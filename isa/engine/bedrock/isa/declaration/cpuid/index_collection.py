"""`index.yaml` in a CPUID leaf directory: the list of its indices."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.cpuid.index import CpuidIndexDeclaration


class CpuidIndexCollectionDeclaration(GenericItemCollectionDeclaration[CpuidIndexDeclaration]):
    """The indices of a CPUID leaf, each read at its directory."""

    FILE = "index.yaml"
