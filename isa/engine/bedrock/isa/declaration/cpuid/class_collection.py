"""`class.yaml` in `cpuid/`: the list of CPUID classes."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.cpuid.class_ import CpuidClassDeclaration


class CpuidClassCollectionDeclaration(GenericItemCollectionDeclaration[CpuidClassDeclaration]):
    """The CPUID classes, each read at its directory."""

    FILE = "class.yaml"
