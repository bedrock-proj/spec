"""Instruction encoding `Variant` and `InstructionForm` declarations (D5, D7)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace, Pattern
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.instruction.encoding import (
    FormLengthBounds,
    InstructionRecord,
    VariantLength,
    measure_form,
    measure_variant,
)
from bedrock.instruction.implicit import ImplicitAccess
from bedrock.instruction.implicit.memory import ImplicitMemory
from bedrock.instruction.implicit.register import ImplicitRegister
from bedrock.instruction.implicit.stack import ImplicitStack
from bedrock.instruction.operand import Operand, Place, WidthMixin, bind_operand_name
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed.immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed.register import FixedRegisterOperand
from bedrock.instruction.operand.fixed.size import FixedSizeOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.next import NextInstructionOperand
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.instruction.operand.register.pair import RegisterPairOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.restriction import OverlapRestriction, SumRestriction
from bedrock.instruction.syntax import MnemonicAlias, SyntaxLine, build_syntax_line
from bedrock.opcode_space import ByteSegment, OpcodeSpace, Space, byte_rows
from bedrock.unit import Unit

BASE_OPERAND_KINDS: Mapping[str, type[Operand]] = {
    "register": RegisterOperand,
    "register_pair": RegisterPairOperand,
    "immediate": ImmediateOperand,
    "size": SizeOperand,
    "table": TableOperand,
    "ea": EaOperand,
    "relative_target": RelativeTargetOperand,
    "control_register": ControlRegisterOperand,
    "cpuid_index": CpuidIndexOperand,
}

BASE_FIXED_KINDS: Mapping[str, type[Operand]] = {
    "register": FixedRegisterOperand,
    "size": FixedSizeOperand,
    "value": FixedImmediateOperand,
    "next_instruction": NextInstructionOperand,
}

IMPLICIT_KINDS: Mapping[str, type[ImplicitAccess]] = {
    "register": ImplicitRegister,
    "memory": ImplicitMemory,
    "stack": ImplicitStack,
}


def parse_implicit_map(raw: object) -> dict[str, ImplicitAccess]:
    """Validate an instruction or form `implicit:` mapping against `IMPLICIT_KINDS`."""
    if not isinstance(raw, Mapping):
        raise ValueError(f"implicit must be a mapping, got {type(raw).__name__}")
    result: dict[str, ImplicitAccess] = {}
    for key, entry in raw.items():
        if isinstance(entry, ImplicitAccess):
            result[str(key)] = entry
            continue
        if not isinstance(entry, Mapping):
            raise ValueError(f"implicit entry {key!r} must be a mapping, got {type(entry).__name__}")
        kind = entry.get("kind")
        model = IMPLICIT_KINDS.get(kind) if isinstance(kind, str) else None
        if model is None:
            raise ValueError(f"unknown implicit access kind {kind!r} on {key!r}")
        result[str(key)] = model.model_validate(dict(entry))
    return result


def _parse_operand_map(
    raw: object,
    *,
    place: Place,
    base_kinds: Mapping[str, type[Operand]],
    context_key: str,
    info: ValidationInfo,
) -> dict[str, Operand]:
    if not isinstance(raw, Mapping):
        raise ValueError(f"{place.value} operands must be a mapping, got {type(raw).__name__}")
    kinds: dict[str, type[Operand]] = dict(base_kinds)
    if isinstance(info.context, Mapping):
        extra = info.context.get(context_key)
        if isinstance(extra, Mapping):
            kinds.update(extra)

    result: dict[str, Operand] = {}
    for key, entry in raw.items():
        key_str = str(key)
        if isinstance(entry, Operand):
            result[key_str] = entry
            continue
        letter = key_str if place == Place.FIELD else None
        payload = bind_operand_name(key_str, entry, place=place, letter=letter)
        kind = payload.get("kind")
        model = kinds.get(kind) if isinstance(kind, str) else None
        if model is None:
            raise ValueError(f"unknown {place.value} operand kind {kind!r} for {key_str!r}")
        result[key_str] = model.model_validate(payload, context=info.context)
    return result


class Variant(BaseModel):
    """One bit-pattern encoding and appended payload bit lengths for an `InstructionForm`."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    encoding: Pattern
    bits: dict[str, int] = Field(default_factory=dict)

    @field_validator("encoding", mode="before")
    @classmethod
    def _parse_encoding(cls, value: object) -> Pattern:
        if isinstance(value, Pattern):
            return value
        if isinstance(value, str):
            return Pattern(value)
        raise ValueError(f"variant encoding must be a bit pattern string, got {type(value).__name__}")

    @field_validator("bits")
    @classmethod
    def _positive_payload_bits(cls, value: dict[str, int]) -> dict[str, int]:
        for name, width in value.items():
            if width <= 0:
                raise ValueError(f"payload bits for {name!r} must be positive, got {width}")
        return value


class InstructionForm(BaseModel):
    """One encoding and operand layout of an `Instruction` (`forms[*]` in `instruction.yaml`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    opcode_space: Ref[Space]
    variants: tuple[Variant, ...] = Field(min_length=1)
    fields: dict[str, Operand] = Field(default_factory=dict)
    payload: dict[str, Operand] = Field(default_factory=dict)
    fixed: dict[str, Operand] = Field(default_factory=dict)
    implicit: dict[str, ImplicitAccess] = Field(default_factory=dict)
    syntax_order: tuple[str, ...] = ()
    required_cpuid: tuple[Ref[PredicateField], ...] = ()
    overlaps: tuple[OverlapRestriction, ...] = ()
    sums: tuple[SumRestriction, ...] = ()

    @field_validator("fields", mode="before")
    @classmethod
    def _parse_fields(cls, raw: object, info: ValidationInfo) -> dict[str, Operand]:
        return _parse_operand_map(
            raw,
            place=Place.FIELD,
            base_kinds=BASE_OPERAND_KINDS,
            context_key="operand_kinds",
            info=info,
        )

    @field_validator("payload", mode="before")
    @classmethod
    def _parse_payload(cls, raw: object, info: ValidationInfo) -> dict[str, Operand]:
        return _parse_operand_map(
            raw,
            place=Place.PAYLOAD,
            base_kinds=BASE_OPERAND_KINDS,
            context_key="operand_kinds",
            info=info,
        )

    @field_validator("fixed", mode="before")
    @classmethod
    def _parse_fixed(cls, raw: object, info: ValidationInfo) -> dict[str, Operand]:
        return _parse_operand_map(
            raw,
            place=Place.FIXED,
            base_kinds=BASE_FIXED_KINDS,
            context_key="fixed_kinds",
            info=info,
        )

    @field_validator("implicit", mode="before")
    @classmethod
    def _parse_implicit(cls, raw: object) -> dict[str, ImplicitAccess]:
        return parse_implicit_map(raw)

    @model_validator(mode="after")
    def _validate_internal_names(self) -> Self:
        by_name: dict[str, Operand] = {}
        for operand in (*self.fields.values(), *self.payload.values(), *self.fixed.values()):
            if operand.name in by_name:
                raise ValueError(f"duplicate operand name {operand.name!r} inside instruction form")
            by_name[operand.name] = operand
        seen_syntax: set[str] = set()
        for name in self.syntax_order:
            if name in seen_syntax:
                raise ValueError(f"duplicate operand {name!r} in syntax_order")
            if name not in by_name:
                raise ValueError(f"syntax_order references undeclared operand {name!r}")
            seen_syntax.add(name)
        return self

    @property
    def operands_by_name(self) -> dict[str, Operand]:
        """All operands declared on this form (`fields`, `payload`, `fixed`) keyed by operand name."""
        result: dict[str, Operand] = {op.name: op for op in self.fields.values()}
        result.update(self.payload)
        result.update(self.fixed)
        return result

    def operand(self, name: str) -> Operand | None:
        """Look up a form operand by its architectural operand name."""
        return self.operands_by_name.get(name)

    def syntax_line(self, mnemonic: str, aliases: tuple[MnemonicAlias, ...] = ()) -> SyntaxLine:
        """Compute the derived assembly `SyntaxLine` for this form (D7)."""
        return build_syntax_line(mnemonic, self.syntax_order, self.operands_by_name, aliases)

    def all_required_cpuid(
        self,
        unit: Unit | None,
        instruction_cpuid: tuple[Ref[PredicateField], ...],
    ) -> tuple[PredicateField, ...]:
        """Return all CPUID predicates required to execute this form: the availability of `unit` and of the units it
        depends on (U-101), then the instruction's and the form's own (U-189, D7).
        """
        seen: dict[Any, PredicateField] = {}
        refs: list[Ref[PredicateField]] = []
        if unit is not None:
            refs.extend(owner.availability for owner in (unit, *unit.dependencies()) if owner.availability is not None)
        refs.extend(instruction_cpuid)
        refs.extend(self.required_cpuid)
        for ref in refs:
            seen.setdefault(ref.path, ref.target)
        return tuple(seen.values())

    def sail_function_name(self, instruction_name: str, form_index: int) -> str:
        """Return the canonical Sail handler identifier for this form (D5)."""
        return f"{instruction_name.lower()}_form_{form_index}"

    def syntax_lines(self, mnemonic: str, aliases: tuple[MnemonicAlias, ...] = ()) -> tuple[str, ...]:
        """Return one assembly syntax string per variant plus any aliases for documentation."""
        syntax = self.syntax_line(mnemonic, aliases)
        suffix = ""
        if isinstance(syntax.size_operand, FixedSizeOperand):
            suffix += f".{syntax.size_operand.target.target.identity}"
        elif isinstance(syntax.size_operand, SizeOperand):
            names = [size.identity for size in syntax.size_operand.allowed_sizes()]
            suffix += f".{names[0]}" if len(names) == 1 else f".{{{'|'.join(names)}}}"
        for ord_op in syntax.order_tables:
            suffix += f"/{ord_op.name}"
        payload_names = set(self.payload)
        lines: list[str] = []
        for variant in self.variants:
            widths = self.widths(variant)
            listed = [self.operands_by_name[name].written(widths, payload_names) for name in self.syntax_order]
            tail = " " + ", ".join(listed) if listed else ""
            lines.append(f"{syntax.mnemonic}{suffix}{tail}")
        prefix = f"{syntax.mnemonic}{suffix}"
        alias_lines = [f"{alias.name}{suffix}{line[len(prefix) :]}" for alias in aliases for line in lines]
        return tuple(dict.fromkeys([*lines, *alias_lines]))

    def documented_operands(self) -> tuple[tuple[str, Operand], ...]:
        """Return `(letter_or_empty, Operand)` rows in field, payload, fixed order."""
        return (
            *tuple(self.fields.items()),
            *tuple(("", op) for op in self.payload.values()),
            *tuple(("", op) for op in self.fixed.values()),
        )

    def constraints(self) -> tuple[Any, ...]:
        """Return declared operand constraints across all operands on this form."""
        return tuple(c for op in self.operands_by_name.values() if (c := op.constraint_data()) is not None)

    def variant_bit_rows(self, variant: Variant) -> tuple[tuple[int, tuple[tuple[ByteSegment, ...], ...]], ...]:
        """Return 8-byte diagram chunks `(first_byte, bytes)` of this variant's opcode-space encoding."""
        space = self.opcode_space.target
        return byte_rows(space.framing.bits + variant.encoding.bits)

    def own_requirements(
        self,
        unit: Unit | None,
        instruction_cpuid: tuple[Ref[PredicateField], ...],
        shared: tuple[PredicateField, ...],
    ) -> tuple[PredicateField, ...]:
        """CPUID predicates for this form when forms do not all share the same predicate set."""
        return () if shared else self.all_required_cpuid(unit, instruction_cpuid)

    def widths(self, variant: Variant) -> dict[str, int]:
        """Return field and payload bit widths indexed by operand name for `variant`."""
        result = {op.name: variant.encoding.single_run(letter).width for letter, op in self.fields.items()}
        result.update(variant.bits)
        return result

    def record(self, variant: Variant) -> InstructionRecord:
        """Return the `InstructionRecord` structure for `variant`."""
        return InstructionRecord.of(
            self.opcode_space.target,
            variant.encoding,
            self.fields.items(),
            ((op, variant.bits[name]) for name, op in self.payload.items()),
        )

    def _variant_lengths(self, opcode_space: OpcodeSpace, where: str) -> tuple[VariantLength, ...]:
        space = self.opcode_space.target
        lengths: list[VariantLength] = []
        for idx, variant in enumerate(self.variants):
            lengths.append(
                measure_variant(
                    opcode_space,
                    space,
                    variant.encoding,
                    variant.bits,
                    where=f"{where}.variants[{idx}]",
                )
            )
        return tuple(lengths)

    def length_bounds(self, opcode_space: OpcodeSpace, where: str = "form") -> FormLengthBounds:
        """Compute encoded opcode + payload byte length bounds for this form (D7)."""
        return measure_form(self._variant_lengths(opcode_space, where))

    def check(
        self,
        instruction_path: Path,
        form_index: int,
        instruction_operands: Mapping[str, object],
        opcode_space: OpcodeSpace,
        _spec: Spec,
        *,
        key_spaces: Mapping[Any, KeySpace[Pattern]] | None = None,
    ) -> None:
        """Verify encoding letters, payload bits, operand widths, restrictions, and opcode space fit."""
        where = f"{instruction_path}.forms[{form_index}]"
        space = self.opcode_space.target
        operands = self.operands_by_name
        declared_letters = set(self.fields)

        self._variant_lengths(opcode_space, where)
        for v_idx, variant in enumerate(self.variants):
            v_where = f"{where}.variants[{v_idx}]"
            encoding_letters = set(variant.encoding.letters)
            if encoding_letters != declared_letters:
                missing = sorted(declared_letters - encoding_letters)
                extra = sorted(encoding_letters - declared_letters)
                raise LoadError(f"{v_where}: encoding field letters mismatch (missing={missing}, extra={extra})")
            for letter, op in self.fields.items():
                run = variant.encoding.single_run(letter)
                op.check_encoding_width(run.width, f"{v_where}.fields.{letter}")
            if set(variant.bits) != set(self.payload):
                raise LoadError(
                    f"{v_where}: variant.bits {sorted(variant.bits)} must match payload keys {sorted(self.payload)}"
                )
            for p_name, op in self.payload.items():
                op.check_payload_bits(variant.bits[p_name], f"{v_where}.payload.{p_name}")
            if key_spaces is not None and space.path in key_spaces:
                patterns: tuple[Pattern, ...] = (variant.encoding,)
                for letter, op in self.fields.items():
                    restricted = op.allowed_encodings(
                        variant.encoding.single_run(letter).width, f"{v_where}.fields.{letter}"
                    )
                    if restricted is not None:
                        patterns = tuple(
                            pat.with_value(letter, value) for pat in patterns for value in sorted(restricted)
                        )
                for pat in patterns:
                    key_spaces[space.path].add(pat, instruction_path)

        for op in operands.values():
            op.check_in_form(operands, where)
            if isinstance(op, WidthMixin) and isinstance(op.width, str):
                ref_op = operands.get(op.width)
                if not isinstance(ref_op, (SizeOperand, FixedSizeOperand, RegisterOperand)):
                    raise LoadError(
                        f"{where}: operand {op.name!r} width references {op.width!r}, "
                        "which is not a size or register operand"
                    )

        for overlap in self.overlaps:
            for op_name in overlap.operands:
                if op_name not in operands:
                    raise LoadError(f"{where}: overlap restriction references unknown operand {op_name!r}")

        for sum_rule in self.sums:
            for op_name in sum_rule.operands:
                if op_name not in operands:
                    raise LoadError(f"{where}: sum restriction references unknown operand {op_name!r}")
            below_op = operands.get(sum_rule.below)
            if not isinstance(below_op, (SizeOperand, FixedSizeOperand)):
                raise LoadError(f"{where}: sum restriction below={sum_rule.below!r} must reference a size operand")

        for syn_name in self.syntax_order:
            if syn_name not in instruction_operands:
                raise LoadError(f"{where}: syntax_order operand {syn_name!r} missing from instruction.operands")
