"""`section_flags.yaml`: the processor-specific section flags."""

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration


class SectionFlagsDeclaration(Declaration):
    """The `sh_flags` bits the processor defines, each a value with its name."""

    flags: ListCollection[NamedValueDeclaration]
