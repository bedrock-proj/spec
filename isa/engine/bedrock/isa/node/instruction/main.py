"""`instruction.yaml` as a node: an instruction and its forms."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self, cast

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.instruction.form.field import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.form.fixed import GenericInstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload import GenericInstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.implicit import InstructionImplicitDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration
from bedrock.isa.declaration.opcode_space.classed import OpcodeSpaceClassedSpaceDeclaration
from bedrock.isa.declaration.opcode_space.main import OpcodeSpaceHeaderSpaceDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration
from bedrock.isa.declaration.size.set import SizeSetDeclaration
from bedrock.isa.node.control_register import ControlRegisterNode
from bedrock.isa.node.cpuid.leaf import CpuidLeafNode
from bedrock.isa.node.ea.form.main import EaFormNode
from bedrock.isa.node.ea.profile import EaProfileNode
from bedrock.isa.node.event.frame.main import ProcessorEventFrameNode
from bedrock.isa.node.field_table import FieldTableNode
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.main import RegisterNode
from bedrock.isa.node.stack_record.main import StackRecordNode
from bedrock.isa.node.state_record.main import StateRecordNode
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree

type _Instruction = GenericInstructionDeclaration[
    GenericInstructionFormDeclaration[
        GenericInstructionFormFixedOperandDeclaration[object], GenericInstructionFormPayloadOperandDeclaration[object]
    ]
]


def _implicit(implicit: Mapping[str, InstructionImplicitDeclaration]) -> Iterator[NodeReference]:
    for operand in implicit.values():
        if operand.register_ is not None:
            yield NodeReference(operand.register_, nodes=(RegisterNode, ControlRegisterNode))
        if operand.record is not None:
            yield NodeReference(operand.record, nodes=(StackRecordNode, StateRecordNode, ProcessorEventFrameNode))


def _field(field: InstructionFormFieldDeclaration) -> Iterator[NodeReference]:
    if field.group is not None:
        yield NodeReference(field.group, nodes=(RegisterGroupNode,))
    if field.profile is not None:
        yield NodeReference(field.profile, nodes=(EaProfileNode,))
    if field.table is not None:
        yield NodeReference(field.table, nodes=(FieldTableNode,), members=(SizeSetDeclaration,))
    if isinstance(field.width, SpecificationReferenceDeclaration):
        yield NodeReference(field.width, members=(GenericOperandSizeDeclaration,))
    for excluded in field.excluded:
        if isinstance(excluded, SpecificationReferenceDeclaration):
            yield NodeReference(excluded, nodes=(EaFormNode,) if field.kind == "ea" else (RegisterNode,))


def _names(allowed: ScalarSetDeclaration[int] | ScalarSetDeclaration[str]) -> ScalarSetDeclaration[str] | None:
    # The set as names, or `None` when it writes a number anywhere.
    bounds: list[object] = [*allowed.values]
    for range_ in allowed.ranges:
        bounds += [range_.start, range_.end]
    if any(isinstance(bound, int) for bound in bounds):
        return None
    if any(_names(inner) is None for inner in allowed.sets):
        return None
    return cast(ScalarSetDeclaration[str], allowed)


@dataclass(frozen=True, slots=True, kw_only=True)
class InstructionNode(Node):
    """An instruction of any module: the places of its forms take registers, groups, EA profiles and forms, tables,
    sizes, opcode spaces, CPUID leaves and fields, and records."""

    declaration: _Instruction

    @property
    def references(self) -> Iterator[NodeReference]:
        declaration = self.declaration
        if declaration.required_cpuid is not None:
            yield NodeReference(declaration.required_cpuid, members=(GenericBitLayoutFieldDeclaration,))
        yield from _implicit(declaration.implicit)
        for form in declaration.forms:
            yield NodeReference(
                form.opcode_space, members=(OpcodeSpaceHeaderSpaceDeclaration, OpcodeSpaceClassedSpaceDeclaration)
            )
            for field in form.fields:
                yield from _field(field)
            for fixed in form.fixed:
                if fixed.register_ is not None:
                    yield NodeReference(fixed.register_, nodes=(RegisterNode,))
                if fixed.size is not None:
                    yield NodeReference(fixed.size, members=(GenericOperandSizeDeclaration,))
            for payload in form.payload:
                if payload.leaf is not None:
                    yield NodeReference(payload.leaf, nodes=(CpuidLeafNode,))
            yield from _implicit(form.implicit)
            if form.required_cpuid is not None:
                yield NodeReference(form.required_cpuid, members=(GenericBitLayoutFieldDeclaration,))

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """An alias's `value` (D11), a field's `allowed` (D24) and its `excluded` names are entries of the field's
        `table`, a range running in table order."""
        path = self.make_file(self.declaration).path
        for index, form in enumerate(self.declaration.forms):
            for field in form.fields:
                if field.table is None:
                    continue
                names = FieldTableNode.resolve_table_entry_names(field.table, tree)
                where = f"form {index} field {field.operand}"
                if field.allowed is not None:
                    allowed = _names(field.allowed)
                    if allowed is None:
                        yield NodeFailure(path, "table_name", f"{where} allows numbers; it names table entries")
                    elif missing := allowed.expand(names)[1]:
                        yield NodeFailure(path, "table_name", f"{where} allows {missing}, not in its table")
                excluded = [name for name in field.excluded if isinstance(name, str) and name not in names]
                if excluded:
                    yield NodeFailure(path, "table_name", f"{where} excludes {excluded}, not in its table")
                for alias in self.declaration.aliases:
                    if alias.operand == field.operand and alias.value not in names:
                        message = f"alias {alias.name} sets {alias.value}, not in the table of {where}"
                        yield NodeFailure(path, "table_name", message)

    @classmethod
    def of(cls, declaration: _Instruction, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
