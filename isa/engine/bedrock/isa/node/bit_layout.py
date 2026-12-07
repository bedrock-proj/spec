"""A layout as the nodes read it: the references it holds, and the pattern it has or refers to."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutField, GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.node.reference import NodeReference

# The tree resolves a layout's reference; this module names it only in annotations.
if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree

type _Layout = GenericBitLayoutPatternDeclaration[BitLayoutField] | SpecificationReferenceDeclaration


@dataclass(frozen=True, slots=True)
class NodeBitLayout:
    """`layout`, written in place as a pattern or as a reference to a register format."""

    layout: _Layout

    @property
    def references(self) -> Iterator[NodeReference]:
        """The register format the layout refers to, and the state each field saves (a register or a control
        register)."""
        # The nodes of these kinds hold layouts and import this module, so it imports them when it runs.
        from bedrock.isa.node.control_register import ControlRegisterNode
        from bedrock.isa.node.register.format import RegisterFormatNode
        from bedrock.isa.node.register.main import RegisterNode

        if isinstance(self.layout, SpecificationReferenceDeclaration):
            yield NodeReference(self.layout, nodes=(RegisterFormatNode,))
            return
        for field in self.layout.fields:
            if isinstance(field, GenericBitLayoutFieldDeclaration) and field.state is not None:
                yield NodeReference(field.state, nodes=(RegisterNode, ControlRegisterNode))

    def resolve_pattern(self, tree: "SpecificationTree") -> GenericBitLayoutPatternDeclaration[BitLayoutField]:
        """The pattern written in place, or that of the register format the layout refers to."""
        # The register format node holds a layout and imports this module, so it is imported when this runs.
        from bedrock.isa.node.register.format import RegisterFormatNode

        layout = self.layout
        while isinstance(layout, SpecificationReferenceDeclaration):
            layout = tree.resolve(layout, RegisterFormatNode).declaration.layout
        return layout

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        """The field `names[0]` names, or with a second name, that field's value of that name."""
        fields = [field for field in self.resolve_pattern(tree).fields if field.name == names[0]]
        if not fields or not isinstance(field := fields[0], Declaration):
            return None
        if len(names) == 1:
            return field
        if len(names) == 2 and isinstance(field, GenericBitLayoutFieldDeclaration):
            values = [value for value in field.values if value.name == names[1]]
            return values[0] if values else None
        return None
