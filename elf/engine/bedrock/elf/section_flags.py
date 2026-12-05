"""SectionFlags: the processor-specific section flags."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class SectionFlags(FileDeclarationNode[Unparsed]):
    file_name = "section_flags.yaml"
