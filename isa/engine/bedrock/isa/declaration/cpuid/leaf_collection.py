"""`leaf.yaml` in a CPUID class directory: the list of its leaves."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.cpuid.leaf import CpuidLeafDeclaration


class CpuidLeafCollectionDeclaration(GenericItemCollectionDeclaration[CpuidLeafDeclaration]):
    """The leaves of a CPUID class, each read at its directory."""

    FILE = "leaf.yaml"
