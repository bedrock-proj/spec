"""ISA specification aggregate root (`Isa`), multi-unit loader, visibility and whole-spec checks."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path as FsPath
from typing import Any

from pydantic import BaseModel

from bedrock.chapter import Chapter, load_chapters
from bedrock.control_register import ControlRegister, check_control_registers
from bedrock.cpuid import CpuidClass, CpuidIndex, CpuidLeaf
from bedrock.cpuid.discovery import discovery_leaves
from bedrock.cpuid.field.number import NumberField
from bedrock.cpuid.header import CpuidHeader, HeaderField, selector
from bedrock.debug import TriggerSlot
from bedrock.declaration.array import expand_array
from bedrock.declaration.augment import Augment, is_augment, merge_layout_pattern, parse_augment
from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace, Name, Pattern
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.prose import resolve_prose
from bedrock.declaration.reference import Ref
from bedrock.declaration.source import read_yaml
from bedrock.declaration.specification import (
    Spec,
    load_directory,
    load_file,
    read_listing,
    resolve_references,
    topological_order,
)
from bedrock.ea.form import Form as EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.profile import Profile
from bedrock.event import OWN, Event
from bedrock.event.classes import EventClass, SelectorPolicy
from bedrock.event.error_code import ErrorCode
from bedrock.event.frame import Frame
from bedrock.event.frame.field.code import EventCodeField
from bedrock.event.frame.type import FrameType
from bedrock.instruction import Instruction
from bedrock.instruction.implicit import Access
from bedrock.instruction.implicit.memory import ImplicitMemory
from bedrock.instruction.implicit.stack import ImplicitStack
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.next import NextInstructionOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.words import InstructionWords
from bedrock.layout import Layout, LayoutMixin
from bedrock.layout.field import Field as LayoutField
from bedrock.layout.format import Format
from bedrock.opcode_space import OpcodeSpace
from bedrock.page_table import PageTable
from bedrock.record import Record
from bedrock.record.field.value import ValueField
from bedrock.record.slot.packed import PackedSlot
from bedrock.record.stack import StackRecord
from bedrock.record.state import StateRecord, StateRecordPlace
from bedrock.register import Register, find_by_role
from bedrock.register.group import RegisterGroup
from bedrock.role import Role
from bedrock.size import BYTE, Size, SizeDeclaration, load_size_declaration
from bedrock.specification.extension import ExtensionContract, load_extension_contract
from bedrock.specification.kinds import UnitKinds, assemble_unit_kinds
from bedrock.term import TERMS, Term
from bedrock.unit import Unit
from bedrock.value_table import Row, ValueTable
from bedrock.value_table.condition_code import ConditionCodeTable
from bedrock.value_table.memory_order import MemoryOrderTable


@dataclass(frozen=True)
class StackAccessRow:
    """SP-relative byte bounds and slot offsets for one instruction's implicit stack access."""

    instruction: Instruction
    access: Access
    low_offset: int
    high_offset: int
    slots: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class CpuidDiscoveryData:
    """Computed discovery leaf coordinates and entries for one extension `Unit`."""

    unit: Unit
    class_value: int
    leaf_number: int
    header: tuple[HeaderField, ...]
    indices: tuple[CpuidIndex, ...]

    @property
    def selector(self) -> int:
        return selector(self.class_value, self.leaf_number)


@dataclass(frozen=True)
class CpuidFieldRelation:
    """Extra cross-reference meaning attached to a CPUID result field (`D7`)."""

    kind: str
    unit: Unit | None = None
    depends: tuple[Unit, ...] = ()
    unavailable_event: Event | None = None
    whole: tuple[Instruction, ...] = ()
    partial: tuple[Instruction, ...] = ()
    register: Register | None = None
    range_start: int | None = None
    range_end: int | None = None
    fixed_value: int | None = None


@dataclass(frozen=True)
class RecordPartBounds:
    """Aggregate byte sizes across all encoding forms and descriptors in an `Isa`."""

    min_space_bytes: int
    max_space_bytes: int
    descriptor_bytes: tuple[int, ...]
    payload_bytes: tuple[int, ...]
    max_padding_bytes: int


def _iter_refs(value: object, entities: Mapping[Path, Entity], *, is_root: bool = True) -> Iterable[Ref[Any]]:
    """Yield every `Ref` belonging directly to an `Entity` (stopping at registered child entities)."""
    if isinstance(value, Ref):
        yield value
        return
    if isinstance(value, Entity) and not is_root and value.path in entities:
        return
    if isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            yield from _iter_refs(getattr(value, field_name), entities, is_root=False)
        return
    if isinstance(value, Mapping):
        for item in value.values():
            yield from _iter_refs(item, entities, is_root=False)
        return
    if isinstance(value, (tuple, list)):
        for item in value:
            yield from _iter_refs(item, entities, is_root=False)


class Isa(Spec):
    """Loaded ISA specification across base and active extensions (`D5`, `D7`, `Q9`)."""

    def __init__(self, root: FsPath) -> None:
        super().__init__(root, Path.parse("isa"))
        self.units: Collection[Name, Unit] = Collection(Path.parse("isa/units"), Unit)
        self._unit_by_entity: dict[Path, Path] = {}
        self._augments: list[tuple[Unit, str, Augment]] = []

    def track_unit_ownership(self, unit_path: Path, paths: Iterable[Path]) -> None:
        """Record which `Unit` declared each entity `Path` for visibility checking."""
        for path in paths:
            self._unit_by_entity[path] = unit_path

    def owning_unit(self, path: Path) -> Path | None:
        """Return the declaring unit `Path` for an entity `path`."""
        return self._unit_by_entity.get(path)

    def unit_of(self, entity: Entity) -> Unit | None:
        """Return the `Unit` declaring `entity`, if tracked."""
        owner = self.owning_unit(entity.path)
        if owner is None:
            return None
        return next((unit for unit in self.units.elements if unit.path == owner), None)

    @property
    def base_unit(self) -> Unit:
        """The single base ISA `Unit` (`isa/base.yaml`)."""
        return next(unit for unit in self.units.elements if unit.is_base)

    @property
    def word_size(self) -> Size:
        """Architectural word `Size` from `base.yaml`'s `word:` reference (Q9)."""
        assert self.base_unit.word is not None
        return self.base_unit.word.target

    @property
    def word_bits(self) -> int:
        """Architectural word width in bits."""
        return self.word_size.bits

    @property
    def word_bytes(self) -> int:
        """Architectural word width in bytes."""
        return self.word_size.bytes

    @property
    def address_bits(self) -> int:
        """Architectural virtual/effective address width derived from the PC register width (D7)."""
        pc = self.register_by_role(Role.PROGRAM_COUNTER)
        if pc.effective_layout is not None:
            return pc.effective_layout.pattern.width
        group_path = Path(segments=pc.path.segments[:-1])
        group = self.require(group_path, RegisterGroup)
        if group.bits is not None:
            return group.bits
        return self.word_bits

    @property
    def event_code_bits(self) -> int:
        """The bits of an event code: the width of the frame's event code field (U-142)."""
        (field,) = self.all(EventCodeField)
        return field.bits.width

    @property
    def slot_bytes(self) -> int:
        """Stack and record slot stride in bytes derived from `base.yaml`'s `word` size (D15, Q9)."""
        return self.word_bytes

    @property
    def payload_align(self) -> int:
        """Architectural payload alignment in bytes derived from `Frame.align` (D15, Q9)."""
        return self.frame().align

    def register_by_role(self, role: Role) -> Register:
        """Resolve the single architectural `Register` bearing `role`."""
        return find_by_role(self, role)

    def by_role(self, role: Role) -> Register | EaForm:
        """Resolve any unique architectural entity (`Register` or EA `Form`) bearing `role`."""
        matches: list[Register | EaForm] = []
        for entity in self.entities.values():
            if isinstance(entity, (Register, EaForm)) and entity.role is role:
                matches.append(entity)
        if not matches:
            raise LoadError(f"no declaration with role {role.value!r}")
        if len(matches) > 1:
            paths = ", ".join(str(item.path) for item in matches)
            raise LoadError(f"multiple declarations claim role {role.value!r}: {paths}")
        return matches[0]

    def opcode_space(self) -> OpcodeSpace:
        """Return the unique `OpcodeSpace` declaration."""
        spaces = [entity for entity in self.entities.values() if isinstance(entity, OpcodeSpace)]
        if len(spaces) != 1:
            raise LoadError(f"expected exactly 1 OpcodeSpace declaration, found {len(spaces)}")
        return spaces[0]

    def instruction_words(self) -> InstructionWords:
        """Return the base `InstructionWords` wording declaration."""
        return self.require(Path.parse("isa/INSTRUCTION_WORDS"), InstructionWords)

    def frame(self) -> Frame:
        """Return the architectural event `Frame` declaration."""
        return self.require(Path.parse("isa/event/FRAME"), Frame)

    def instructions(self) -> tuple[Instruction, ...]:
        """All loaded `Instruction` declarations in unit/listing order."""
        seen: dict[Path, Instruction] = {}
        for entity in self.entities.values():
            if isinstance(entity, Instruction):
                seen[entity.path] = entity
        return tuple(seen.values())

    def flags_readers(self) -> tuple[Instruction, ...]:
        """Instructions that read architectural `FLAGS` directly or via a condition code (D7)."""
        return tuple(inst for inst in self.instructions() if inst.flags.reads_flags)

    def flags_writers(self) -> tuple[Instruction, ...]:
        """Instructions that modify any `FLAGS` bit (D7)."""
        return tuple(inst for inst in self.instructions() if inst.flags.writes_flags)

    def field_index_entities(self) -> tuple[Entity, ...]:
        """All entities whose fields appear in the manual's field index (D7)."""
        result = [
            entity
            for entity in self.entities.values()
            if isinstance(entity, LayoutMixin) and entity.layout is not None and any(entity.layout.labelled())
        ]
        result.sort(key=lambda item: (item.display_name.casefold(), str(item.path)))
        return tuple(result)

    def unit_chapters(self, unit: Unit) -> tuple[Chapter, ...]:
        """Chapters declared by `unit` in listing order."""
        coll = self.collections.get(unit.path.child("chapters"))
        return tuple(coll.elements) if coll is not None else ()

    def unit_instructions(self, unit: Unit) -> tuple[Instruction, ...]:
        """Instructions declared by `unit` in listing order."""
        coll = self.collections.get(unit.path.child("instructions"))
        return tuple(coll.elements) if coll is not None else ()

    def unit_for_collection(self, collection: Collection[Any, Any]) -> Unit:
        """Return the owning `Unit` matching the longest path prefix of `collection`."""
        matches = [
            unit
            for unit in self.units.elements
            if collection.path.segments[: len(unit.path.segments)] == unit.path.segments
        ]
        return max(matches, key=lambda unit: len(unit.path.segments))

    def repeat_instruction(self) -> Instruction:
        """Return the unique repeat-prefix instruction identified by `NextInstructionOperand`."""
        matches = [
            inst
            for inst in self.instructions()
            if any(isinstance(op, NextInstructionOperand) for form in inst.forms for op in form.fixed.values())
        ]
        if len(matches) != 1:
            raise LoadError(f"expected one repeat instruction with next_instruction operand, found {len(matches)}")
        return matches[0]

    def table_users(self, table: ValueTable[Any]) -> tuple[Instruction, ...]:
        """Instructions with an operand selecting entries from `table`, sorted by name."""
        found = [
            inst
            for inst in self.instructions()
            if any(
                isinstance(op, TableOperand) and op.table.path == table.path
                for form in inst.forms
                for op in form.operands_by_name.values()
            )
        ]
        found.sort(key=lambda inst: inst.identity)
        return tuple(found)

    def supervisor_instructions(self) -> tuple[Instruction, ...]:
        """Instructions restricted to supervisor privilege, sorted by name."""
        return tuple(
            sorted(
                (inst for inst in self.instructions() if inst.privilege is Privilege.SUPERVISOR),
                key=lambda inst: inst.identity,
            )
        )

    def memory_pair_instructions(self) -> tuple[Instruction, ...]:
        """Instructions having a form with more than one EA operand, sorted by name."""
        found = [
            inst
            for inst in self.instructions()
            if any(sum(isinstance(op, EaOperand) for op in form.operands_by_name.values()) > 1 for form in inst.forms)
        ]
        found.sort(key=lambda inst: inst.identity)
        return tuple(found)

    def stack_accesses(self) -> tuple[StackAccessRow, ...]:
        """Implicit stack access bounds and slot offsets sorted by instruction name."""
        rows: list[StackAccessRow] = []
        for inst in sorted(self.instructions(), key=lambda item: item.identity):
            seen: dict[Path, ImplicitStack] = {}
            for imp in (*inst.implicit.values(), *(imp for form in inst.forms for imp in form.implicit.values())):
                if isinstance(imp, ImplicitStack) and isinstance(imp.record.target, StackRecord):
                    seen.setdefault(imp.record.path, imp)
            for imp in seen.values():
                placement = imp.record.target.place()
                low = -placement.size if imp.access is Access.WRITE else 0
                rows.append(
                    StackAccessRow(
                        instruction=inst,
                        access=imp.access,
                        low_offset=low,
                        high_offset=low + placement.size,
                        slots=tuple((slot.name, low + slot.offset) for slot in placement.slots),
                    )
                )
        return tuple(rows)

    def state_record_transfers(
        self,
    ) -> tuple[tuple[StateRecord, tuple[Instruction, ...], tuple[Instruction, ...]], ...]:
        """For each `StateRecord`, `(record, writers, readers)` from instruction implicit accesses."""
        readers: dict[Path, list[Instruction]] = {}
        writers: dict[Path, list[Instruction]] = {}
        for inst in self.instructions():
            for imp in (*inst.implicit.values(), *(imp for form in inst.forms for imp in form.implicit.values())):
                if isinstance(imp, ImplicitMemory) and isinstance(imp.record.target, StateRecord):
                    bucket = writers if imp.access is Access.WRITE else readers
                    target_list = bucket.setdefault(imp.record.path, [])
                    if inst not in target_list:
                        target_list.append(inst)
        return tuple(
            (rec, tuple(writers.get(rec.path, ())), tuple(readers.get(rec.path, ()))) for rec in self.all(StateRecord)
        )

    def all_register_groups(self) -> tuple[RegisterGroup, ...]:
        return self.all(RegisterGroup)

    def all_control_registers(self) -> tuple[ControlRegister, ...]:
        return tuple(sorted(self.all(ControlRegister), key=lambda cr: cr.selector))

    def all_stack_records(self) -> tuple[StackRecord, ...]:
        return self.all(StackRecord)

    def all_terms(self) -> tuple[Term, ...]:
        return tuple(sorted(self.all(Term), key=lambda term: term.name.casefold()))

    def all_sizes(self) -> tuple[tuple[Size, Unit], ...]:
        """All `Size` declarations paired with their declaring `Unit` in unit order."""
        rows: list[tuple[Size, Unit]] = []
        for unit in self.units.elements:
            for decl in self.all(SizeDeclaration):
                if decl.owner_path == unit.path:
                    for size in decl.sizes:
                        rows.append((size, unit))
        return tuple(rows)

    def all_event_classes(self) -> tuple[EventClass, ...]:
        return self.all(EventClass)

    def all_events_ordered(self) -> tuple[tuple[int, Event, ErrorCode | None, Unit | None], ...]:
        """All fixed-code events sorted by 32-bit event code with error layout and owning unit."""
        rows: list[tuple[int, Event, ErrorCode | None, Unit | None]] = []
        for ec_cls in self.all(EventClass):
            if ec_cls.selector_policy is not SelectorPolicy.FIXED:
                continue
            for ev in ec_cls.events:
                rows.append((ec_cls.code(ev), ev, ev.error_layout, self.unit_of(ev)))
        rows.sort(key=lambda item: item[0])
        return tuple(rows)

    def error_code_users(self, code: ErrorCode) -> tuple[Event, ...]:
        """Events referencing `code` as their error-code layout."""
        return tuple(ev for ev in self.all(Event) if ev.error_layout is code)

    def added_entity_units(self) -> dict[Path, str]:
        """Map `#<member>` paths added by an extension onto an entity owned by another unit to the extension's name."""
        names = {unit.path: unit.display_name for unit in self.units.elements}
        added: dict[Path, str] = {}
        for entity in self.entities.values():
            if entity.path.fragment is None:
                continue
            parent_path = entity.path.parent
            parent_owner = self.owning_unit(parent_path) if parent_path is not None else None
            member_owner = self.owning_unit(entity.path)
            if member_owner is not None and parent_owner is not None and member_owner != parent_owner:
                added[entity.path] = names[member_owner]
        return added

    def entity_holder(self, owner: Entity) -> Entity | None:
        """The nearest declaration with a source file that encloses `owner`, other than a unit."""
        cur: Path | None = owner.path.parent
        while cur is not None:
            candidate = self.get(cur)
            if candidate is not None and candidate.source_file and not isinstance(candidate, Unit):
                return candidate
            cur = cur.parent if cur.segments else None
        return None

    def ea_source_profile(self, profile: Profile) -> Profile:
        """Parent `Profile` owning forms shared into `profile`."""
        first = profile.shared[0].target
        return next(p for p in self.all(Profile) if any(form.path == first.path for form in p.forms))

    def cpuid_discovery(self, unit: Unit) -> CpuidDiscoveryData:
        """Compute CPUID extension discovery leaf metadata for `unit`."""
        assert unit.availability is not None
        avail = unit.availability.target
        assert avail.path.parent is not None
        dir_index = self.require(avail.path.parent, CpuidIndex)
        assert dir_index.path.parent is not None
        dir_leaf = self.require(dir_index.path.parent, CpuidLeaf)
        assert dir_leaf.path.parent is not None
        ext_cls = self.require(dir_leaf.path.parent, CpuidClass)
        leaf_map = discovery_leaves(dir_leaf, self.word_bits)
        leaf_number = leaf_map[avail.path]
        indices = tuple(idx for idx in self.all(CpuidIndex) if self.owning_unit(idx.path) == unit.path)
        return CpuidDiscoveryData(
            unit=unit,
            class_value=ext_cls.value,
            leaf_number=leaf_number,
            header=CpuidHeader.INFORMATION,
            indices=indices,
        )

    def register_name(self, role: Role) -> str:
        """Return display name of the single architectural register carrying `role`."""
        return self.register_by_role(role).display_name

    def cpuid_field_relations(self) -> dict[Path, CpuidFieldRelation]:
        """Build typed field relation records for CPUID feature predicates and bounded number fields."""
        unavailable = self.opcode_space().unavailable_event.target
        relations: dict[Path, CpuidFieldRelation] = {}
        for unit in self.units.elements:
            if unit.availability is not None:
                relations[unit.availability.path] = CpuidFieldRelation(
                    kind="extension",
                    unit=unit,
                    depends=unit.dependencies(),
                    unavailable_event=unavailable,
                )
        whole: dict[Path, list[Instruction]] = {}
        partial: dict[Path, list[Instruction]] = {}
        for inst in self.instructions():
            for ref in inst.required_cpuid:
                whole.setdefault(ref.path, []).append(inst)
            for form in inst.forms:
                for ref in form.required_cpuid:
                    bucket = partial.setdefault(ref.path, [])
                    if inst not in bucket:
                        bucket.append(inst)
        for path in {*whole, *partial}:
            relations[path] = CpuidFieldRelation(
                kind="feature",
                whole=tuple(whole.get(path, ())),
                partial=tuple(partial.get(path, ())),
                unavailable_event=unavailable,
            )
        for reg in self.all(Register):
            if reg.availability is not None:
                relations[reg.availability.path] = CpuidFieldRelation(kind="register", register=reg)
        for idx in self.all(CpuidIndex):
            if idx.layout is None:
                continue
            for fld in idx.layout.fields:
                if isinstance(fld, NumberField):
                    span = idx.field_range(fld)
                    if span is not None:
                        relations[fld.path] = CpuidFieldRelation(
                            kind="number_range", range_start=span.start, range_end=span.end
                        )
                    elif fld.value is not None:
                        relations[fld.path] = CpuidFieldRelation(kind="number_value", fixed_value=fld.value)
        return relations

    def record_part_bounds(self) -> RecordPartBounds:
        """Collect opcode-space, descriptor, payload, and padding byte counts across the ISA."""
        space = self.opcode_space()
        descriptors = sorted({length for form in self.all(EaForm) for length in form.escape_lengths()})
        payloads: set[int] = {
            enc.payload.bits // BYTE
            for form in self.all(EaForm)
            if isinstance(form, CompactForm)
            for enc in form.encodings(self.address_bits)
            if enc.payload is not None
        }
        payloads |= {
            bits // BYTE
            for inst in self.instructions()
            for form in inst.forms
            for variant in form.variants
            for bits in variant.bits.values()
        }
        return RecordPartBounds(
            min_space_bytes=space.min_bytes(),
            max_space_bytes=space.max_bytes(),
            descriptor_bytes=tuple(descriptors),
            payload_bytes=tuple(sorted(payloads)),
            max_padding_bytes=space.max_length - space.shortest_extended_bytes(),
        )

    def opcode_space_examples(self) -> tuple[tuple[Instruction, int], ...]:
        """First `(Instruction, form_index)` per `Space` in declaration order."""
        chosen: dict[Path, tuple[Instruction, int]] = {}
        for inst in self.instructions():
            for idx, form in enumerate(inst.forms):
                chosen.setdefault(form.opcode_space.path, (inst, idx))
        return tuple(chosen[space.path] for space in self.opcode_space().spaces if space.path in chosen)

    def group_member_owners(self, group: RegisterGroup) -> dict[Path, str]:
        """Return `{member.path: extension_name}` when a group combines members from multiple units."""
        names = {unit.path: "" if unit.is_base else unit.display_name for unit in self.units.elements}
        owners = {
            member.path: names[owner]
            for member in group.members
            if (owner := self.owning_unit(member.path)) is not None
        }
        return owners if len(set(owners.values())) > 1 else {}

    def unique_formats_used_by(self, group: RegisterGroup, described: set[Path]) -> tuple[Format, ...]:
        """Return shared `Format`s introduced by `group`'s members not yet in `described`."""
        found: list[Format] = []
        for member in group.members:
            if member.format is not None and member.format.path not in described:
                described.add(member.format.path)
                found.append(member.format.target)
        return tuple(found)

    def shared_control_register_groups(self) -> tuple[tuple[Format | None, tuple[ControlRegister, ...]], ...]:
        """Group control registers by shared `Format` (preserving first selector order)."""
        ordered = self.all_control_registers()
        shown: set[Path] = set()
        groups: list[tuple[Format | None, tuple[ControlRegister, ...]]] = []
        for cr in ordered:
            if cr.format is None:
                groups.append((None, (cr,)))
                continue
            fmt = cr.format.target
            if fmt.path in shown:
                continue
            shown.add(fmt.path)
            members = tuple(m for m in ordered if m.format is not None and m.format.path == fmt.path)
            groups.append((fmt, members))
        return tuple(groups)


def _bind_with_prose(entity: Entity, path: Path, source_file: str, owner_path: Path, root: FsPath) -> None:
    member_dir = (root / source_file).parent
    prose_refs = resolve_prose(entity.prose, member_dir, source_file, str(path))
    entity.bind_location(path, source_file, owner_path, prose_refs)


def _register_and_track(isa: Isa, entity: Entity, unit_path: Path) -> None:
    isa.register(entity)
    isa.track_unit_ownership(unit_path, (entity.path,))


def _load_companion_tables(
    isa: Isa,
    owner: LayoutMixin[Any],
    owner_dir: str,
    owner_path: Path,
    unit_path: Path,
) -> None:
    for table_name in owner.value_tables:
        before = set(isa.entities)
        table = load_file(
            isa,
            Kind(model=ValueTable[Row], file=f"{table_name}.yaml", path_segment=""),
            owner_dir,
            owner_path,
        )
        if table is None:
            raise LoadError(f"{owner_path}: missing value table {owner_dir}/{table_name}.yaml")
        table.register_rows(isa)
        isa.track_unit_ownership(unit_path, set(isa.entities) - before)


def _load_cpuid(isa: Isa, unit_dir: str, unit_path: Path) -> None:
    cpuid_dir = f"{unit_dir}/cpuid"
    if not (isa.root / cpuid_dir).is_dir():
        return
    before = set(isa.entities)
    cpuid_path = unit_path.child("cpuid")
    if (isa.root / cpuid_dir / "classes" / "class.yaml").is_file():
        classes = load_directory(isa, Kind(model=CpuidClass, plural="classes", noun="class"), cpuid_dir, cpuid_path)
        for cpuid_cls in classes:
            cls_dir = FsPath(cpuid_cls.source_file).parent.as_posix()
            leaves = load_directory(
                isa,
                Kind(model=CpuidLeaf, plural="leaves", noun="leaf", path_segment="", required=False),
                cls_dir,
                cpuid_cls.path,
            )
            for leaf in leaves:
                cpuid_cls.leaves.add(leaf, Name(leaf.identity))
                leaf_dir = FsPath(leaf.source_file).parent.as_posix()
                indices = load_directory(
                    isa,
                    Kind(model=CpuidIndex, plural="indices", noun="index", path_segment="", required=False),
                    leaf_dir,
                    leaf.path,
                )
                for idx in indices:
                    leaf.indices.add(idx, Name(idx.identity))
                    idx.register_fields(isa)
                    idx_dir = FsPath(idx.source_file).parent.as_posix()
                    _load_companion_tables(isa, idx, idx_dir, idx.path, unit_path)

    if (isa.root / cpuid_dir / "indices" / "index.yaml").is_file():
        standalone_indices = load_directory(
            isa,
            Kind(model=CpuidIndex, plural="indices", noun="index"),
            cpuid_dir,
            cpuid_path,
        )
        for idx in standalone_indices:
            idx.register_fields(isa)
            idx_dir = FsPath(idx.source_file).parent.as_posix()
            _load_companion_tables(isa, idx, idx_dir, idx.path, unit_path)
    isa.track_unit_ownership(unit_path, set(isa.entities) - before)


def _load_registers(isa: Isa, unit: Unit, unit_kinds: UnitKinds, ctx: Mapping[str, object]) -> None:
    reg_root_dir = f"{unit.root_dir}/registers"
    if not (isa.root / reg_root_dir).is_dir():
        return
    reg_root_path = unit.path.child("registers")
    before = set(isa.entities)

    if (isa.root / reg_root_dir / "formats" / "format.yaml").is_file():
        formats = load_directory(isa, Kind(model=Format, plural="formats", noun="format"), reg_root_dir, reg_root_path)
        for fmt in formats:
            fmt.register_fields(isa)
            cr_prose = resolve_prose(
                fmt.control_register_prose, (isa.root / fmt.source_file).parent, fmt.source_file, str(fmt.path)
            )
            fmt.bind_control_register_prose(cr_prose)

    reg_collection: Collection[Name, RegisterGroup] = Collection(reg_root_path, RegisterGroup)
    listing = f"{reg_root_dir}/register.yaml"
    if (isa.root / listing).is_file():
        for group_slug in read_listing(isa.root, listing):
            group_rel = f"{reg_root_dir}/{group_slug}/group.yaml"
            group_data = read_yaml(isa.root, group_rel)
            if not isinstance(group_data, dict):
                raise LoadError("register group must be a mapping", file=group_rel)
            if is_augment(group_data):
                aug = parse_augment(group_data, group_rel, isa.root / reg_root_dir / group_slug, unit.path)
                isa._augments.append((unit, "register_group", aug))
                continue
            group = unit_kinds.register_group.model_validate(group_data, context=ctx)
            _bind_with_prose(group, reg_root_path.child(group.identity), group_rel, unit.path, isa.root)
            isa.register(group)
            reg_collection.add(group, Name(group.identity))
            _load_group_members(isa, group, f"{reg_root_dir}/{group_slug}", unit_kinds.register, ctx, unit.path)
    if reg_collection.elements:
        isa.register_collection(reg_collection)

    isa.track_unit_ownership(unit.path, set(isa.entities) - before)


def _load_group_members(
    isa: Isa,
    group: RegisterGroup,
    group_dir: str,
    reg_model: type[Register],
    ctx: Mapping[str, object],
    unit_path: Path,
) -> None:
    member_listing = f"{group_dir}/register.yaml"
    if not (isa.root / member_listing).is_file():
        return
    for reg_slug in read_listing(isa.root, member_listing):
        reg_rel = f"{group_dir}/{reg_slug}/register.yaml"
        for item in expand_array(read_yaml(isa.root, reg_rel), reg_rel):
            reg = reg_model.model_validate(item, context=ctx)
            _bind_with_prose(reg, group.path.child(reg.identity), reg_rel, unit_path, isa.root)
            _register_and_track(isa, reg, unit_path)
            before_fields = set(isa.entities)
            reg.register_fields(isa)
            _load_companion_tables(isa, reg, f"{group_dir}/{reg_slug}", reg.path, unit_path)
            isa.track_unit_ownership(unit_path, set(isa.entities) - before_fields)
            group.members.add(reg, Name(reg.identity))


def _load_control_registers(isa: Isa, unit: Unit, unit_kinds: UnitKinds, ctx: Mapping[str, object]) -> None:
    cr_dir = f"{unit.root_dir}/control_registers"
    listing = f"{cr_dir}/control_register.yaml"
    if not (isa.root / listing).is_file():
        return
    cr_root = unit.path.child("control_registers")
    cr_collection: Collection[Name, ControlRegister] = Collection(cr_root, ControlRegister)
    for slug in read_listing(isa.root, listing):
        rel = f"{cr_dir}/{slug}/control_register.yaml"
        raw = read_yaml(isa.root, rel)
        if not isinstance(raw, dict):
            raise LoadError("control register must be a mapping", file=rel)
        if is_augment(raw):
            aug = parse_augment(raw, rel, isa.root / cr_dir / slug, unit.path)
            isa._augments.append((unit, "control_register", aug))
            continue
        before = set(isa.entities)
        cr = unit_kinds.control_register.model_validate(raw, context=ctx)
        _bind_with_prose(cr, cr_root.child(cr.identity), rel, unit.path, isa.root)
        isa.register(cr)
        cr_collection.add(cr, Name(cr.identity))
        cr.register_fields(isa)
        _load_companion_tables(isa, cr, f"{cr_dir}/{slug}", cr.path, unit.path)
        isa.track_unit_ownership(unit.path, set(isa.entities) - before)
    if cr_collection.elements:
        isa.register_collection(cr_collection)


def _load_records(isa: Isa, unit: Unit) -> None:
    before = set(isa.entities)
    if (isa.root / unit.root_dir / "stack_records" / "stack_record.yaml").is_file():
        stack_records = load_directory(
            isa,
            Kind(model=StackRecord, plural="stack_records", noun="stack_record"),
            unit.root_dir,
            unit.path,
        )
        for rec in stack_records:
            rec.register_slots(isa)

    state_dir = f"{unit.root_dir}/state_records"
    state_root = unit.path.child("state_records")
    state_collection: Collection[Name, StateRecord] = Collection(state_root, StateRecord)
    for stem, place_kind in (("user", StateRecordPlace.USER), ("supervisor", StateRecordPlace.SUPERVISOR)):
        rel = f"{state_dir}/{stem}.yaml"
        if not (isa.root / rel).is_file():
            continue
        raw = read_yaml(isa.root, rel)
        if not isinstance(raw, dict):
            raise LoadError("state record must be a mapping", file=rel)
        payload = dict(raw)
        payload.setdefault("place_kind", place_kind)
        state_rec = StateRecord.model_validate(payload)
        _bind_with_prose(state_rec, state_root.child(state_rec.identity), rel, unit.path, isa.root)
        isa.register(state_rec)
        state_collection.add(state_rec, Name(state_rec.identity))
        state_rec.register_slots(isa)
    if state_collection.elements:
        isa.register_collection(state_collection)
    isa.track_unit_ownership(unit.path, set(isa.entities) - before)


def _load_events(isa: Isa, unit: Unit, unit_kinds: UnitKinds, ctx: Mapping[str, object]) -> None:
    event_dir = f"{unit.root_dir}/event"
    if not (isa.root / event_dir).is_dir():
        return
    event_path = unit.path.child("event")
    before = set(isa.entities)

    frame_rel = f"{event_dir}/frame.yaml"
    if (isa.root / frame_rel).is_file():
        frame_data = read_yaml(isa.root, frame_rel)
        if not isinstance(frame_data, dict):
            raise LoadError("frame declaration must be a mapping", file=frame_rel)
        if is_augment(frame_data):
            isa._augments.append(
                (unit, "frame_slot", parse_augment(frame_data, frame_rel, isa.root / event_dir, unit.path))
            )
        else:
            frame = unit_kinds.frame.model_validate(frame_data, context=ctx)
            _bind_with_prose(frame, event_path.child(frame.identity), frame_rel, event_path, isa.root)
            isa.register(frame)
            frame.register_slots(isa)

    if (isa.root / event_dir / "frame_types" / "frame_type.yaml").is_file():
        load_directory(isa, Kind(model=FrameType, plural="frame_types", noun="frame_type"), event_dir, event_path)

    if (isa.root / event_dir / "error_codes" / "error_code.yaml").is_file():
        error_codes = load_directory(
            isa, Kind(model=ErrorCode, plural="error_codes", noun="error_code"), event_dir, event_path
        )
        for ec in error_codes:
            ec.register_fields(isa)
            _load_companion_tables(isa, ec, FsPath(ec.source_file).parent.as_posix(), ec.path, unit.path)

    cls_root = event_path.child("classes")
    cls_collection: Collection[Name, EventClass] = Collection(cls_root, EventClass)
    cls_listing = f"{event_dir}/classes/class.yaml"
    if (isa.root / cls_listing).is_file():
        for cls_slug in read_listing(isa.root, cls_listing):
            cls_dir = f"{event_dir}/classes/{cls_slug}"
            cls_rel = f"{cls_dir}/class.yaml"
            cls_data = read_yaml(isa.root, cls_rel)
            if not isinstance(cls_data, dict):
                raise LoadError("event class must be a mapping", file=cls_rel)
            if is_augment(cls_data):
                isa._augments.append(
                    (unit, "event_class", parse_augment(cls_data, cls_rel, isa.root / cls_dir, unit.path))
                )
                continue
            ec_cls = unit_kinds.event_class.model_validate(cls_data, context=ctx)
            _bind_with_prose(ec_cls, cls_root.child(ec_cls.identity), cls_rel, event_path, isa.root)
            isa.register(ec_cls)
            cls_collection.add(ec_cls, Name(ec_cls.identity))
            _load_class_events(isa, ec_cls, cls_dir, unit_kinds.event, ctx, unit.path)
    if cls_collection.elements:
        isa.register_collection(cls_collection)

    isa.track_unit_ownership(unit.path, set(isa.entities) - before)


def _load_class_events(
    isa: Isa,
    ec_cls: EventClass,
    cls_dir: str,
    event_model: type[Event],
    ctx: Mapping[str, object],
    unit_path: Path,
) -> None:
    ev_listing = f"{cls_dir}/event.yaml"
    if not (isa.root / ev_listing).is_file():
        return
    for ev_slug in read_listing(isa.root, ev_listing):
        ev_rel = f"{cls_dir}/{ev_slug}/event.yaml"
        ev_data = read_yaml(isa.root, ev_rel)
        if not isinstance(ev_data, dict):
            raise LoadError("event must be a mapping", file=ev_rel)
        ev = event_model.model_validate(ev_data, context=ctx)
        _bind_with_prose(ev, ec_cls.path.child(ev.identity), ev_rel, unit_path, isa.root)
        ev.bind_class_value(ec_cls.value)
        _register_and_track(isa, ev, unit_path)
        ec_cls.events.add(ev, Name(ev.identity))
        if ev.error_code == OWN:
            before_own = set(isa.entities)
            own_ec = load_file(
                isa,
                Kind(model=ErrorCode, file="error_code.yaml", path_segment=""),
                f"{cls_dir}/{ev_slug}",
                ev.path,
            )
            if own_ec is None:
                raise LoadError(f"{ev.path}: error_code is own, missing {cls_dir}/{ev_slug}/error_code.yaml")
            own_ec.register_fields(isa)
            _load_companion_tables(isa, own_ec, f"{cls_dir}/{ev_slug}", own_ec.path, unit_path)
            ev.bind_own_error_code(own_ec)
            isa.track_unit_ownership(unit_path, set(isa.entities) - before_own)


def _load_ea(isa: Isa, unit: Unit, unit_kinds: UnitKinds, ctx: Mapping[str, object]) -> None:
    ea_dir = f"{unit.root_dir}/ea"
    ea_file = f"{ea_dir}/ea.yaml"
    if not (isa.root / ea_file).is_file():
        return
    before = set(isa.entities)
    profile_data = read_yaml(isa.root, ea_file)
    if not isinstance(profile_data, dict):
        raise LoadError("EA profile must be a mapping", file=ea_file)
    profile = unit_kinds.profile.model_validate(profile_data, context=ctx)
    _bind_with_prose(profile, unit.path.child(profile.identity), ea_file, unit.path, isa.root)
    isa.register(profile)

    form_listing = f"{ea_dir}/forms/form.yaml"
    if (isa.root / form_listing).is_file():
        for slug in read_listing(isa.root, form_listing):
            form_rel = f"{ea_dir}/forms/{slug}/form.yaml"
            raw = read_yaml(isa.root, form_rel)
            if not isinstance(raw, dict):
                raise LoadError("EA form must be a mapping", file=form_rel)
            kind = raw.get("kind")
            form_cls = unit_kinds.ea_form_kinds.get(kind) if isinstance(kind, str) else None
            if form_cls is None:
                raise LoadError(f"unknown EA form kind {kind!r}", file=form_rel)
            form = form_cls.model_validate(raw, context=ctx)
            _bind_with_prose(form, profile.path.child(form.identity), form_rel, profile.path, isa.root)
            isa.register(form)
            profile.forms.add(form, Name(form.identity))
    isa.track_unit_ownership(unit.path, set(isa.entities) - before)


def _load_misc_unit_declarations(isa: Isa, unit: Unit, unit_kinds: UnitKinds, ctx: Mapping[str, object]) -> None:
    before = set(isa.entities)
    load_size_declaration(isa, unit.root_dir, unit.path, size_model=unit_kinds.size)

    for fname, model in (("condition_code.yaml", ConditionCodeTable), ("memory_order.yaml", MemoryOrderTable)):
        rel = f"{unit.root_dir}/{fname}"
        if (isa.root / rel).is_file():
            raw = read_yaml(isa.root, rel)
            table = model.model_validate(raw, context=ctx)
            _bind_with_prose(table, unit.path.child(table.identity), rel, unit.path, isa.root)
            isa.register(table)
            table.register_rows(isa)

    if (isa.root / unit.root_dir / "opcode_space.yaml").is_file():
        op_space = load_file(isa, Kind(model=OpcodeSpace, file="opcode_space.yaml"), unit.root_dir, unit.path)
        assert op_space is not None
        op_space.register_spaces(isa)

    if (isa.root / unit.root_dir / "page_table" / "page_table.yaml").is_file():
        pt = load_file(isa, Kind(model=PageTable, file="page_table.yaml"), f"{unit.root_dir}/page_table", unit.path)
        assert pt is not None
        pt.register_members(isa)
        _load_companion_tables(isa, pt, f"{unit.root_dir}/page_table", pt.path, unit.path)

    if (isa.root / unit.root_dir / "debug" / "trigger_slot.yaml").is_file():
        trig = load_file(
            isa,
            Kind(model=TriggerSlot, file="trigger_slot.yaml"),
            f"{unit.root_dir}/debug",
            unit.path.child("debug"),
        )
        assert trig is not None
        trig.register_words(isa)

    words_rel = f"{unit.root_dir}/instructions/words.yaml"
    if (isa.root / words_rel).is_file():
        words = InstructionWords.model_validate(read_yaml(isa.root, words_rel), context=ctx)
        _bind_with_prose(words, unit.path.child(words.identity), words_rel, unit.path, isa.root)
        isa.register(words)

    inst_listing = f"{unit.root_dir}/instructions/instruction.yaml"
    if (isa.root / inst_listing).is_file():
        inst_root = unit.path.child("instructions")
        inst_collection: Collection[Name, Instruction] = Collection(inst_root, unit_kinds.instruction)
        for slug in read_listing(isa.root, inst_listing):
            inst_rel = f"{unit.root_dir}/instructions/{slug}/instruction.yaml"
            inst_raw = read_yaml(isa.root, inst_rel)
            inst = unit_kinds.instruction.model_validate(inst_raw, context=ctx)
            _bind_with_prose(inst, inst_root.child(inst.identity), inst_rel, unit.path, isa.root)
            isa.register(inst)
            inst_collection.add(inst, Name(inst.identity))
            for tbl_slug in inst.operand_tables:
                tbl_rel = f"{unit.root_dir}/instructions/{slug}/{tbl_slug}.yaml"
                tbl_raw = read_yaml(isa.root, tbl_rel)
                if not isinstance(tbl_raw, Mapping):
                    raise LoadError(f"{inst.path}: operand table must be a mapping", file=tbl_rel)
                tbl_kind = tbl_raw.get("kind")
                if tbl_kind is None:
                    tbl_cls: type[ValueTable[Any]] = ValueTable[Row]
                elif isinstance(tbl_kind, str) and tbl_kind in unit_kinds.table_kinds:
                    tbl_cls = unit_kinds.table_kinds[tbl_kind]
                else:
                    raise LoadError(f"{inst.path}: unknown operand table kind {tbl_kind!r}", file=tbl_rel)
                op_table = tbl_cls.model_validate(tbl_raw, context=ctx)
                _bind_with_prose(op_table, inst.path.child(op_table.identity), tbl_rel, unit.path, isa.root)
                isa.register(op_table)
                op_table.register_rows(isa)
        isa.register_collection(inst_collection)

    chapters = load_chapters(isa.root, unit.root_dir, unit.path)
    if chapters.elements:
        isa.register_collection(chapters)
    load_directory(isa, TERMS, unit.root_dir, unit.path)

    for extra in unit_kinds.extra_kinds:
        if extra.kind.file is not None:
            loaded = load_file(isa, extra.kind, unit.root_dir, unit.path)
            if loaded is not None and extra.register_members is not None:
                extra.register_members(loaded, isa)
        else:
            for item in load_directory(isa, extra.kind, unit.root_dir, unit.path):
                if extra.register_members is not None:
                    extra.register_members(item, isa)

    isa.track_unit_ownership(unit.path, set(isa.entities) - before)


def _merge_layout_augment(
    isa: Isa, target_entity: Entity, target: LayoutMixin[Any], aug: Augment, unit_path: Path
) -> None:
    overlay_pattern = aug.data.get("layout")
    overlay_fields_raw = aug.data.get("fields")
    if overlay_pattern is None and overlay_fields_raw is None:
        return
    if target.layout is None:
        raise LoadError(f"{aug.target}: cannot augment layout of declaration without a layout", file=aug.source_file)
    base_pattern = target.layout.pattern.bits
    merged_bits = (
        merge_layout_pattern(base_pattern, str(overlay_pattern), aug.source_file)
        if overlay_pattern is not None
        else base_pattern
    )
    merged_by_letter: dict[str, Any] = dict(target.layout.by_letter)
    added_letters: list[str] = []
    if isinstance(overlay_fields_raw, Mapping):
        for letter, raw_field in overlay_fields_raw.items():
            letter_str = str(letter)
            if letter_str in merged_by_letter:
                raise LoadError(f"{aug.target}: augmented field letter {letter_str!r} collides", file=aug.source_file)
            if (
                isinstance(target_entity, PackedSlot)
                and isinstance(raw_field, Mapping)
                and raw_field.get("kind") == "value"
            ):
                merged_by_letter[letter_str] = ValueField.model_validate(dict(raw_field))
            else:
                merged_by_letter[letter_str] = LayoutField.model_validate(raw_field)
            added_letters.append(letter_str)
    new_layout: Layout[Any] = Layout(
        pattern=Pattern(merged_bits),
        fields=Collection(target.layout.fields.path, target.layout.fields.element_type),
        by_letter=merged_by_letter,
    )
    before = set(isa.entities)
    target.layout = new_layout
    for letter_str in added_letters:
        field = new_layout.by_letter[letter_str]
        field.bind_location(target_entity.path.member(field.identity), aug.source_file, target_entity.owner_path)
        isa.register(field)
    isa.track_unit_ownership(unit_path, set(isa.entities) - before)


def _apply_augments(
    isa: Isa,
    kinds_by_unit: Mapping[Path, UnitKinds],
) -> None:
    for unit, kind, aug in isa._augments:
        kinds = kinds_by_unit[unit.path]
        ctx = kinds.validation_context()
        target = isa.require(aug.target, Entity)
        rel_dir = aug.directory.relative_to(isa.root).as_posix()
        if kind == "register_group":
            if not isinstance(target, RegisterGroup):
                raise LoadError(f"{aug.target} is not a RegisterGroup", file=aug.source_file)
            _load_group_members(isa, target, rel_dir, kinds.register, ctx, unit.path)
        elif kind == "event_class":
            if not isinstance(target, EventClass):
                raise LoadError(f"{aug.target} is not an EventClass", file=aug.source_file)
            _load_class_events(isa, target, rel_dir, kinds.event, ctx, unit.path)
        elif kind in ("control_register", "frame_slot"):
            if not isinstance(target, LayoutMixin):
                raise LoadError(f"{aug.target} does not have a Layout", file=aug.source_file)
            _merge_layout_augment(isa, target, target, aug, unit.path)


def _check_visibility(isa: Isa) -> None:
    base_path = isa.base_unit.path
    unit_map = {unit.path: unit for unit in isa.units.elements}
    for entity_path, entity in isa.entities.items():
        owner_unit_path = isa.owning_unit(entity_path)
        if owner_unit_path is None:
            continue
        owner_unit = unit_map[owner_unit_path]
        allowed = {base_path, owner_unit_path, *(dep.path for dep in owner_unit.dependencies())}
        for ref in _iter_refs(entity, isa.entities):
            target_unit = isa.owning_unit(ref.path)
            if target_unit is not None and target_unit not in allowed:
                raise LoadError(
                    f"{entity_path}: unit {owner_unit.identity} cannot reference {ref.path} owned by {target_unit}",
                    file=entity.source_file,
                )


def _check_whole_isa(
    isa: Isa,
    kinds_by_unit: Mapping[Path, UnitKinds],
    contracts: Mapping[Path, ExtensionContract],
) -> None:
    required_roles = (
        Role.PROGRAM_COUNTER,
        Role.STACK_POINTER,
        Role.CODE_SEGMENT,
        Role.STACK_SEGMENT,
        Role.DATA_SEGMENT,
        Role.FLAGS,
        Role.ABSOLUTE,
    )
    for role in Role:
        if role in required_roles or any(
            isinstance(entity, (Register, EaForm)) and entity.role is role for entity in isa.entities.values()
        ):
            isa.by_role(role)

    word_bits = isa.word_bits
    slot_bytes = isa.slot_bytes
    opcode_space = isa.opcode_space()
    flags_reg = isa.register_by_role(Role.FLAGS)

    for entity in isa.entities.values():
        if isinstance(entity, CpuidClass):
            entity.check_leaves(word_bits)
            for leaf in entity.leaves.elements:
                leaf.check_indices(word_bits)
                for idx in leaf.indices.elements:
                    idx.check_result(word_bits)
        elif isinstance(entity, CpuidIndex):
            entity.check_result(word_bits)
        elif isinstance(entity, RegisterGroup):
            entity.check_members(isa)
        elif isinstance(entity, ControlRegister):
            entity.check_layout(word_bits)
        elif isinstance(entity, Record):
            entity.check_slots(isa, slot_bytes)
        elif isinstance(entity, FrameType):
            entity.check(isa.frame(), slot_bytes)
        elif isinstance(entity, ErrorCode):
            entity.check_layout(word_bits)
        elif isinstance(entity, PageTable):
            entity.check(isa, address_bits=isa.address_bits, descriptor_bits=word_bits)
        elif isinstance(entity, TriggerSlot):
            entity.check_words(word_bits)
        elif isinstance(entity, Profile):
            entity.check(isa, isa.address_bits)

    control_regs = [entity for entity in isa.entities.values() if isinstance(entity, ControlRegister)]
    check_control_registers(control_regs, word_bits)

    event_code_fields = [entity for entity in isa.entities.values() if isinstance(entity, EventCodeField)]
    if len(event_code_fields) != 1:
        raise LoadError(f"expected exactly 1 EventCodeField, found {len(event_code_fields)}")
    event_code_bits = isa.event_code_bits
    for entity in isa.entities.values():
        if isinstance(entity, EventClass):
            listing_present = entity.selector_policy is SelectorPolicy.FIXED
            entity.check_events(event_listing_present=listing_present, event_code_bits=event_code_bits)

    key_spaces: dict[Path, KeySpace[Pattern]] = {
        space.path: KeySpace(f"{space.path} opcodes") for space in opcode_space.spaces.elements
    }
    for inst in isa.instructions():
        inst.check(opcode_space, flags_reg, isa, key_spaces=key_spaces)

    for unit in isa.units.elements:
        for extra in kinds_by_unit[unit.path].extra_kinds:
            if extra.check is None:
                continue
            for entity in isa.entities.values():
                if isinstance(entity, extra.kind.model) and isa.owning_unit(entity.path) == unit.path:
                    extra.check(entity, isa)

    for contract in contracts.values():
        for check_fn in contract.checks:
            check_fn(isa)


def load_isa(root: FsPath, *, include_extensions: bool = True, check: bool = True) -> Isa:
    """Load the ISA specification (base and optionally active extensions) from `root`."""
    isa = Isa(root)
    base_data = read_yaml(root, "isa/base.yaml")
    base_unit = Unit.model_validate(base_data)
    base_unit.bind_location(Path.parse("isa"), "isa/base.yaml", Path.parse("isa"))
    isa.units.add(base_unit, Name(base_unit.identity))
    isa.register(base_unit)

    raw_units: list[Unit] = [base_unit]
    ext_listing = "isa/extensions/extension.yaml"
    if include_extensions and (root / ext_listing).is_file():
        for ext_slug in read_listing(root, ext_listing):
            ext_rel = f"isa/extensions/{ext_slug}/extension.yaml"
            ext_unit = Unit.model_validate(read_yaml(root, ext_rel))
            unit_path = Path.parse(f"isa/extensions/{ext_unit.identity}")
            ext_unit.bind_location(unit_path, ext_rel, unit_path)
            isa.units.add(ext_unit, Name(ext_unit.identity))
            isa.register(ext_unit)
            raw_units.append(ext_unit)

    by_path = {unit.path: unit for unit in raw_units}
    ordered_paths = topological_order({unit.path: tuple(dep.path for dep in unit.depends) for unit in raw_units})
    ordered = [by_path[path] for path in ordered_paths]
    isa.units = Collection(Path.parse("isa/units"), Unit)
    for unit in ordered:
        isa.units.add(unit, Name(unit.identity))
        isa.track_unit_ownership(unit.path, (unit.path,))
        for dep in unit.depends:
            dep.resolve(by_path[dep.path] if dep.path in by_path else isa.require(dep.path, Unit))

    contracts: dict[Path, ExtensionContract] = {}
    for unit in ordered:
        if unit.is_base:
            continue
        contract = load_extension_contract(unit, root)
        if contract is not None:
            contracts[unit.path] = contract

    kinds_by_unit = {unit.path: assemble_unit_kinds(unit, ordered, contracts) for unit in ordered}
    for unit in ordered:
        kinds = kinds_by_unit[unit.path]
        ctx = kinds.validation_context()
        _load_misc_unit_declarations(isa, unit, kinds, ctx)
        _load_cpuid(isa, unit.root_dir, unit.path)
        _load_registers(isa, unit, kinds, ctx)
        _load_control_registers(isa, unit, kinds, ctx)
        _load_records(isa, unit)
        _load_events(isa, unit, kinds, ctx)
        _load_ea(isa, unit, kinds, ctx)

    _apply_augments(isa, kinds_by_unit)
    resolve_references(isa)
    if check:
        _check_visibility(isa)
        _check_whole_isa(isa, kinds_by_unit, contracts)
    return isa


def read_isa(root: FsPath, *, include_extensions: bool = True) -> Isa:
    """Load the ISA specification without running whole-spec checks."""
    return load_isa(root, include_extensions=include_extensions, check=False)
