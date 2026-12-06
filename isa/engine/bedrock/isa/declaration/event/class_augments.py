"""`class.yaml` in an extension's directory of a base event class: the base class it adds events to."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventClassAugmentsDeclaration(DirectoryDeclaration):
    """The base event class that an extension's class directory adds events to."""

    FILE = "class.yaml"

    augments: SpecificationReferenceDeclaration
