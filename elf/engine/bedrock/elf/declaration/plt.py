"""`plt.yaml`: the procedure linkage table entry."""

from collections.abc import Sequence
from typing import Self

from pydantic import model_validator

from bedrock.declaration.assembly_string import AssemblyString
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class PltFormDeclaration(Declaration):
    """A form of the entry: its instructions and the property bit that selects it. The default form has no selector."""

    name: str
    selector: SpecificationReferenceDeclaration | None = None
    instructions: Sequence[AssemblyString]


class PltDeclaration(DirectoryDeclaration):
    """The entry's size and alignment, its forms, and the instruction that fills the rest of an entry."""

    FILE = "plt.yaml"

    bytes: int
    align: int
    forms: ListCollection[PltFormDeclaration]
    padding: AssemblyString

    @model_validator(mode="after")
    def _one_default(self) -> Self:
        if sum(form.selector is None for form in self.forms) != 1:
            raise ValueError("exactly one form has no `selector`")
        return self
