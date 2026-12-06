"""`section_flags.yaml`: the processor-specific section flags."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.named_value import NamedValueDeclaration


class SectionFlagsDeclaration(DirectoryDeclaration):
    """The `sh_flags` bits the processor defines, each a value with its name."""

    FILE = "section_flags.yaml"

    flags: ListCollection[NamedValueDeclaration]
