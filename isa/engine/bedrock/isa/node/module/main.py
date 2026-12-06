"""`isa/` as the root node, joined to what every extension adds; and the entry point that builds and checks it."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.frame.slot.layout import ProcessorEventFrameLayoutSlotDeclaration
from bedrock.isa.declaration.instruction.flags.condition import InstructionFlagsConditionDeclaration
from bedrock.isa.declaration.instruction.flags.main import GenericInstructionFlagsDeclaration
from bedrock.isa.declaration.module.main import ModuleDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.condition_code import ConditionCodeNode
from bedrock.isa.node.control_register import ControlRegisterNode
from bedrock.isa.node.control_register_augmentation import ControlRegisterAugmentation
from bedrock.isa.node.cpuid.class_ import CpuidClassNode
from bedrock.isa.node.ea.profile import EaProfileNode
from bedrock.isa.node.event.class_ import ProcessorEventClassNode
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.event.directory import ProcessorEventDirectoryNode
from bedrock.isa.node.event.frame.augmentation import ProcessorEventFrameAugmentation
from bedrock.isa.node.extension import ExtensionNode
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.memory_order import MemoryOrderNode
from bedrock.isa.node.opcode_space.main import OpcodeSpaceNode
from bedrock.isa.node.page_table.main import PageTableNode
from bedrock.isa.node.register.directory import RegisterDirectoryNode
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.group_augmentation import RegisterGroupAugmentation
from bedrock.isa.node.register.main import RegisterNode
from bedrock.isa.node.size.main import SizeNode
from bedrock.isa.node.stack_record.main import StackRecordNode
from bedrock.isa.node.state_record.main import StateRecordNode
from bedrock.isa.node.trigger_slot import TriggerSlotNode
from bedrock.node.error import SpecificationTreeError
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference
from bedrock.node.reference_error import SpecificationReferenceError
from bedrock.node.tree import SpecificationTree

# The base module sees no extension: an augmentation names a base item.
_BASE: frozenset[Path] = frozenset()


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleNode(Node):
    """`isa`: the files of the base module, each under the literal path part its field's mark reads it from, and the
    extensions. Each extension's additions to base items are joined to those items."""

    declaration: ModuleDeclaration
    condition_code: ConditionCodeNode
    memory_order: MemoryOrderNode
    opcode_space: OpcodeSpaceNode
    page_table: PageTableNode
    size: SizeNode
    trigger_slot: TriggerSlotNode
    control_registers: ItemCollectionNode[ControlRegisterNode]
    cpuid: ItemCollectionNode[CpuidClassNode]
    ea: ItemCollectionNode[EaProfileNode]
    event: ProcessorEventDirectoryNode
    extensions: ItemCollectionNode[ExtensionNode]
    instructions: ItemCollectionNode[InstructionNode]
    registers: RegisterDirectoryNode
    stack_records: ItemCollectionNode[StackRecordNode]
    state_records: ItemCollectionNode[StateRecordNode]

    def children(self) -> Mapping[str, Node]:
        return {
            "condition_code": self.condition_code,
            "memory_order": self.memory_order,
            "opcode_space": self.opcode_space,
            "page_table": self.page_table,
            "size": self.size,
            "trigger_slot": self.trigger_slot,
            "control_registers": self.control_registers,
            "cpuid": self.cpuid,
            "ea": self.ea,
            "event": self.event,
            "extensions": self.extensions,
            "instructions": self.instructions,
            "registers": self.registers,
            "stack_records": self.stack_records,
            "state_records": self.state_records,
        }

    def all_registers(self) -> list[RegisterNode]:
        """The registers of every module, each declaration once: the base groups with their augmentations, then the
        groups each extension adds, in list order."""
        groups = [*self.registers.groups.values()]
        for extension in self.extensions.items.values():
            if extension.addition.registers is not None:
                groups.extend(extension.addition.registers.groups.values())
        registers: dict[int, RegisterNode] = {}
        for group in groups:
            for register in group.registers.values():
                registers.setdefault(id(register.declaration), register)
        return list(registers.values())

    def all_instructions(self) -> list[InstructionNode]:
        """The instructions of the base module, then those of each extension, in list order."""
        modules = [
            self.instructions,
            *(extension.addition.instructions for extension in self.extensions.items.values()),
        ]
        return [instruction for module in modules for instruction in module.items.values()]

    def flag_failures(
        self,
        instruction: InstructionNode,
        flags: GenericInstructionFlagsDeclaration[object],
        role: str,
        tree: SpecificationTree,
    ) -> Iterator[NodeFailure]:
        """The names `flags` reads and writes are fields of the layout of the one register whose role is `role`
        (D10)."""
        path = instruction.file(instruction.declaration).path
        registers = [register for register in self.all_registers() if register.declaration.role == role]
        if len(registers) != 1:
            yield NodeFailure(path, "flag_register", f"{len(registers)} registers have the role {role}, not one")
            return
        layout = registers[0].declaration.layout
        if layout is None:
            yield NodeFailure(path, "flag_register", f"the register whose role is {role} has no layout")
            return
        names = {field.name for field in NodeBitLayout(layout).pattern(tree).fields}
        read = () if isinstance(flags.read, InstructionFlagsConditionDeclaration) else flags.read
        unknown = [name for name in (*read, *flags.write) if name not in names]
        if unknown:
            message = f"{unknown} are no fields of {registers[0].name}, whose role is {role}"
            yield NodeFailure(path, "flag_name", message)

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """No two registers have one role, and every instruction's `flags` names fields of the `flags` register
        (D10)."""
        roles: dict[object, list[RegisterNode]] = {}
        for register in self.all_registers():
            if register.declaration.role is not None:
                roles.setdefault(register.declaration.role, []).append(register)
        for role, registers in roles.items():
            if len(registers) > 1:
                for register in registers:
                    path = register.file(register.declaration).path
                    yield NodeFailure(path, "role_repeated", f"{len(registers)} registers have the role {role}")
        for instruction in self.all_instructions():
            if instruction.declaration.flags is not None:
                yield from self.flag_failures(instruction, instruction.declaration.flags, "flags", tree)

    @classmethod
    def of(cls, declaration: ModuleDeclaration, directory: Path, extensions: ItemCollectionNode[ExtensionNode]) -> Self:
        """The node of the base module `declaration`, read at `directory`, with `extensions` and no augmentations."""
        return cls(
            name="isa",
            directory=directory,
            module=None,
            declaration=declaration,
            condition_code=ConditionCodeNode.of(declaration.condition_code, "condition_code", directory, None),
            memory_order=MemoryOrderNode.of(declaration.memory_order, "memory_order", directory, None),
            opcode_space=OpcodeSpaceNode.of(declaration.opcode_space, "opcode_space", directory, None),
            page_table=PageTableNode.of(declaration.page_table, "page_table", directory, None),
            size=SizeNode.of(declaration.size, "size", directory, None),
            trigger_slot=TriggerSlotNode.of(declaration.trigger_slot, "trigger_slot", directory, None),
            control_registers=ItemCollectionNode.of(
                declaration.control_registers,
                "control_registers",
                directory / "control_registers",
                None,
                ControlRegisterNode.of,
            ),
            cpuid=ItemCollectionNode.of(declaration.cpuid, "cpuid", directory / "cpuid", None, CpuidClassNode.of),
            ea=ItemCollectionNode.of(declaration.ea, "ea", directory / "ea", None, EaProfileNode.of),
            event=ProcessorEventDirectoryNode.of(declaration.event, "event", directory / "event", None),
            extensions=extensions,
            instructions=ItemCollectionNode.of(
                declaration.instructions, "instructions", directory / "instructions", None, InstructionNode.of
            ),
            registers=RegisterDirectoryNode.of(declaration.registers, "registers", directory / "registers", None),
            stack_records=ItemCollectionNode.of(
                declaration.stack_records, "stack_records", directory / "stack_records", None, StackRecordNode.of
            ),
            state_records=ItemCollectionNode.of(
                declaration.state_records, "state_records", directory / "state_records", None, StateRecordNode.of
            ),
        )

    @classmethod
    def tree(
        cls, declaration: ModuleDeclaration, directory: Path, additions: Sequence[ExtensionAdditionNode]
    ) -> SpecificationTree:
        """The tree of `isa`: the base module `declaration`, read at `directory`, with each extension of its list
        joined to the node of what it adds, from `additions`, by its directory.

        Three stages run, each to its end, and a stage that fails raises `SpecificationTreeError` with the failures of
        every file before the next one starts (ADR 0058): joining the extensions (their additions, their `depends` and
        what they add to base items), resolving every reference, and the checks that look into other files.
        """
        failures: list[NodeFailure] = []
        extensions = cls._extensions(declaration, directory / "extensions", additions, failures)
        root = cls.of(declaration, directory, extensions)
        base = SpecificationTree({"isa": root})
        order, scopes = cls._module_order(base, extensions, failures)
        root = cls._augmented(root, base, order, failures)
        failed = SpecificationTreeError.of("extensions under isa do not join the base module", failures)
        if failed is not None:
            raise failed
        tree = SpecificationTree({"isa": root}, scopes, base.resolved)
        tree.check_references("isa", scoped=True)
        tree.check_nodes("isa")
        return tree

    @staticmethod
    def _extensions(
        declaration: ModuleDeclaration,
        directory: Path,
        additions: Sequence[ExtensionAdditionNode],
        failures: list[NodeFailure],
    ) -> ItemCollectionNode[ExtensionNode]:
        # Each listed extension, joined to the addition read at its directory; every addition belongs to one.
        by_directory: dict[Path, ExtensionAdditionNode] = {}
        for addition in additions:
            if addition.directory in by_directory:
                failures.append(NodeFailure(addition.directory, "extension_addition", "two additions are read here"))
            by_directory[addition.directory] = addition
        items: dict[str, ExtensionNode] = {}
        for name, item in declaration.extensions.items.items():
            place = directory / name
            found = by_directory.get(place)
            if found is None:
                path = NodeFile(item, place, place).path
                failures.append(NodeFailure(path, "extension_addition", "no node of what this extension adds"))
                continue
            del by_directory[place]
            items[name] = ExtensionNode(name=name, directory=place, module=place, declaration=item, addition=found)
        for addition in by_directory.values():
            failures.append(NodeFailure(addition.directory, "extension_unlisted", "no listed extension is read here"))
        return ItemCollectionNode(
            name="extensions", directory=directory, module=None, declaration=declaration.extensions, items=items
        )

    @staticmethod
    def _module_order(
        tree: SpecificationTree, extensions: ItemCollectionNode[ExtensionNode], failures: list[NodeFailure]
    ) -> tuple[list[ExtensionNode], dict[Path, frozenset[Path]]]:
        # The extensions in `depends` order, those of one rank in list order, and the extensions each one sees.
        nodes = {extension.directory: extension for extension in extensions.items.values()}
        position = {place: index for index, place in enumerate(nodes)}
        graph: dict[Path, list[Path]] = {}
        for extension in nodes.values():
            depended: list[Path] = []
            for reference in extension.declaration.depends:
                try:
                    target = tree.target(NodeReference(reference, nodes=(ExtensionNode,)))
                except SpecificationReferenceError as error:
                    path = extension.file(extension.declaration).path
                    failures.append(NodeFailure(path, error.kind, str(error), reference.text))
                    continue
                if isinstance(target, ExtensionNode):
                    depended.append(target.directory)
            graph[extension.directory] = depended
        sorter = TopologicalSorter(graph)
        try:
            sorter.prepare()
        except CycleError as error:
            for place in dict.fromkeys(error.args[1]):
                path = nodes[place].file(nodes[place].declaration).path
                failures.append(NodeFailure(path, "extension_cycle", "the extensions' `depends` run in a cycle"))
            return list(nodes.values()), {}
        order: list[ExtensionNode] = []
        while sorter.is_active():
            ready = sorted(sorter.get_ready(), key=position.__getitem__)
            order.extend(nodes[place] for place in ready)
            sorter.done(*ready)
        scopes: dict[Path, frozenset[Path]] = {}
        for extension in order:
            seen = {extension.directory}
            for place in graph[extension.directory]:
                seen |= scopes[place]
            scopes[extension.directory] = frozenset(seen)
        return order, scopes

    @staticmethod
    def _base_item[NodeT: Node](
        tree: SpecificationTree,
        expected: NodeReference,
        items: Mapping[str, NodeT],
        file: NodeFile,
        failures: list[NodeFailure],
    ) -> str | None:
        # The name in `items` of the base item an augmentation names.
        try:
            target = tree.target(expected, _BASE)
        except SpecificationReferenceError as error:
            failures.append(NodeFailure(file.path, error.kind, str(error), expected.reference.text))
            return None
        names = [name for name, item in items.items() if item is target]
        if not names:
            failures.append(
                NodeFailure(file.path, "augment_target", "this names no item it adds to", expected.reference.text)
            )
            return None
        return names[0]

    @classmethod
    def _augmented(
        cls, root: Self, tree: SpecificationTree, order: Sequence[ExtensionNode], failures: list[NodeFailure]
    ) -> Self:
        # `root` with the augmentations of every extension, in module order, joined to the base items they name.
        groups: dict[str, list[RegisterGroupAugmentation]] = {}
        classes: dict[str, list[ProcessorEventClassAugmentation]] = {}
        controls: dict[str, list[ControlRegisterAugmentation]] = {}
        frames: list[ProcessorEventFrameAugmentation] = []
        for extension in order:
            addition = extension.addition
            for group in addition.register_group_augmentations:
                expected = NodeReference(group.augments, nodes=(RegisterGroupNode,))
                name = cls._base_item(tree, expected, root.registers.groups, group.files[0], failures)
                if name is not None:
                    groups.setdefault(name, []).append(group)
            for class_ in addition.event_class_augmentations:
                expected = NodeReference(class_.augments, nodes=(ProcessorEventClassNode,))
                name = cls._base_item(tree, expected, root.event.classes, class_.files[0], failures)
                if name is not None:
                    classes.setdefault(name, []).append(class_)
            for control in addition.control_register_augmentations:
                expected = NodeReference(control.augments, nodes=(ControlRegisterNode,))
                name = cls._base_item(tree, expected, root.control_registers.items, control.file, failures)
                if name is not None:
                    controls.setdefault(name, []).append(control)
            for frame in addition.frame_augmentations:
                expected = NodeReference(frame.augments, members=(ProcessorEventFrameLayoutSlotDeclaration,))
                try:
                    slot = tree.target(expected, _BASE)
                    owner = tree.node(frame.augments, _BASE)
                except SpecificationReferenceError as error:
                    failures.append(NodeFailure(frame.file.path, error.kind, str(error), frame.augments.text))
                    continue
                if owner is not root.event.frame:
                    failures.append(NodeFailure(frame.file.path, "augment_target", "this names no slot of the frame"))
                elif isinstance(slot, ProcessorEventFrameLayoutSlotDeclaration) and slot.name != frame.name:
                    message = f"the slot {frame.name} adds to the slot {slot.name}"
                    failures.append(NodeFailure(frame.file.path, "augment_target", message, frame.augments.text))
                else:
                    frames.append(frame)
        new_groups = dict(root.registers.groups)
        for name, group_augmentations in groups.items():
            new_groups[name], repeated = new_groups[name].augmented(group_augmentations)
            failures.extend(repeated)
        new_classes = dict(root.event.classes)
        for name, class_augmentations in classes.items():
            new_classes[name], repeated = new_classes[name].augmented(class_augmentations)
            failures.extend(repeated)
        new_controls = dict(root.control_registers.items)
        for name, control_augmentations in controls.items():
            new_controls[name] = new_controls[name].augmented(control_augmentations)
            try:
                new_controls[name].layout()
            except ValueError as error:
                failures.extend(
                    NodeFailure(control.file.path, "augment_layout", str(error)) for control in controls[name]
                )
        frame_node = root.event.frame.augmented(frames)
        for frame in frames:
            try:
                frame_node.slot_layout(frame.name)
            except ValueError as error:
                failures.append(NodeFailure(frame.file.path, "augment_layout", str(error)))
        return replace(
            root,
            registers=replace(root.registers, groups=new_groups),
            event=replace(root.event, classes=new_classes, frame=frame_node),
            control_registers=replace(root.control_registers, items=new_controls),
        )
