"""The registers an extension adds to a base register group."""

from collections.abc import Mapping
from dataclasses import dataclass

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.file import NodeFile


@dataclass(frozen=True, slots=True)
class RegisterGroupAugmentation:
    """`registers`, which an extension's group directory adds to the base group `augments` names. `files` are the
    directory's `group.yaml` and list file."""

    augments: SpecificationReferenceDeclaration
    registers: Mapping[str, RegisterNode]
    files: tuple[NodeFile, ...]
