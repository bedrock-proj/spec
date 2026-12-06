"""A reference a node holds, with the kinds of target its place takes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration

# `Node` states its references with this type; this module names `Node` only in annotations.
if TYPE_CHECKING:
    from bedrock.node.main import Node


@dataclass(frozen=True, slots=True)
class NodeReference:
    """`reference` at a place of a node: without members it names a node of one of the kinds `nodes`; with members, a
    record of one of the kinds `members`. A place that takes no reference of one sort leaves its kinds empty."""

    reference: SpecificationReferenceDeclaration
    nodes: tuple[type["Node"], ...] = ()
    members: tuple[type[Declaration], ...] = ()
