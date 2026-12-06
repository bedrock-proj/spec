"""`registers/return.yaml`: the registers that return a value, by return class."""

from collections.abc import Mapping

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class RegisterReturnClassDeclaration(Declaration):
    """The registers of a return class and, with `max_bytes`, the most bytes they return."""

    registers: SpecificationReferenceSetDeclaration
    max_bytes: int | None = None


class RegisterReturnDeclaration(DirectoryDeclaration):
    """The register that holds the address of a value returned in memory, and the return classes."""

    FILE = "return.yaml"

    sret_address: SpecificationReferenceDeclaration
    classes: Mapping[str, RegisterReturnClassDeclaration]
