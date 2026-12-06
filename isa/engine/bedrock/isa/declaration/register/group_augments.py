"""`group.yaml` in an extension's directory of a base register group: the base group it adds registers to."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RegisterGroupAugmentsDeclaration(DirectoryDeclaration):
    """The base register group that an extension's group directory adds registers to."""

    FILE = "group.yaml"

    augments: SpecificationReferenceDeclaration
