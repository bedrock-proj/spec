"""`control_register.yaml` as a node: a control register, with the fields extensions add to it."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.control_register import ControlRegisterDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.control_register_augmentation import ControlRegisterAugmentation
from bedrock.node.file import NodeFile
from bedrock.node.layout_join import join_bit_layouts
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlRegisterNode(Node):
    """A control register and the fragments extensions add to it, in module order. `layout` joins them; `#<field>` is
    a field of the joined layout, and `#<field>.<value>` a value of that field."""

    declaration: ControlRegisterDeclaration
    augmentations: tuple[ControlRegisterAugmentation, ...] = ()

    def join_layout(self) -> BitLayoutDeclaration[BitLayoutFieldDeclaration] | None:
        """The layout with the fields of every fragment. Raise `ValueError` when a fragment does not join: when either
        layout is a reference, or as `join_bit_layouts` does."""
        layout = self.declaration.layout
        for augmentation in self.augmentations:
            fragment = augmentation.layout
            if not isinstance(layout, GenericBitLayoutPatternDeclaration):
                raise ValueError("a fragment adds fields to a control register whose layout is not written in place")
            if not isinstance(fragment, GenericBitLayoutPatternDeclaration):
                raise ValueError("a fragment's layout is written in place")
            layout = join_bit_layouts(layout, fragment)
        return layout

    def augment(self, augmentations: Sequence[ControlRegisterAugmentation]) -> Self:
        """This node with `augmentations` after its own."""
        return replace(self, augmentations=(*self.augmentations, *augmentations))

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        layout = self.join_layout()
        return None if layout is None else NodeBitLayout(layout).find_member(names, tree)

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        for augmentation in self.augmentations:
            yield augmentation.file

    @property
    def references(self) -> Iterator[NodeReference]:
        if self.declaration.layout is not None:
            yield from NodeBitLayout(self.declaration.layout).references
        for augmentation in self.augmentations:
            yield from NodeBitLayout(augmentation.layout).references

    @classmethod
    def of(cls, declaration: ControlRegisterDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`, with no fragments."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
