"""`properties.yaml`: the processor-specific GNU program properties."""

from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProgramPropertyBitDeclaration(Declaration):
    """A bit of a property's value: a feature the object has, or the `extension` it uses."""

    name: str
    bit: int
    extension: SpecificationReferenceDeclaration | None = None
    description: LatexString | None = None


class ProgramPropertyDeclaration(Declaration):
    """A property of type `type`. Its value is a set of `bits`, the bits of the property `bits_of` names, or one of
    `values`; linking merges the inputs' values by `merge`."""

    name: str
    type: int
    description: LatexString
    merge: Literal["and", "equal", "or", "or_and"]
    bits: ListCollection[ProgramPropertyBitDeclaration] = ()
    bits_of: str | None = None
    values: ListCollection[NamedValueDeclaration] = ()


class ProgramPropertiesDeclaration(Declaration):
    """The size of a property's data and the properties."""

    data: SpecificationReferenceDeclaration
    properties: ListCollection[ProgramPropertyDeclaration]
