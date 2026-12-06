"""The bits an extension names in a base control register."""

from dataclasses import dataclass

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.node.file import NodeFile


@dataclass(frozen=True, slots=True)
class ControlRegisterAugmentation:
    """The fields of `layout` that the file `file` adds to the base control register `augments` names (CFI's
    fragments, ADR 0034)."""

    augments: SpecificationReferenceDeclaration
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
    file: NodeFile
