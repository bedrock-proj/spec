"""One encoded form of an instruction and its variants."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Annotated, Any

from pydantic import ConfigDict, Field, PrivateAttr, ValidationInfo, model_validator

from bedrock.bits import BitPattern
from bedrock.bits.fields import BitFieldsMixin
from bedrock.bits.key import Pattern
from bedrock.collection import Collection
from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.field import CpuidField
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand, bind_name, named_operands, operand_at
from bedrock.instruction.operand.place import Place
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.operand_sum import OperandSum
from bedrock.instruction.overlap import Overlap
from bedrock.instruction.record import Descriptor, EaChoice, EaField, InstructionRecord, RecordPayload
from bedrock.key.bit_range import BitRange
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.key.slot import Slot
from bedrock.loader.context import LoadContext, validation
from bedrock.local_name import LocalName
from bedrock.notation import SyntaxPlace
from bedrock.opcode_space import OpcodeSpace
from bedrock.ref import Ref
from bedrock.unit.scope import OpcodePattern
from bedrock.variant import Variant

# A payload operand's name to its width in bits.
PayloadBits = dict[str, Annotated[int, Field(gt=0)]]


class FormVariant(Variant):
    """One encoding of the form and the width of each payload operand in it."""

    bits: PayloadBits = {}


class Form(BitFieldsMixin[Operand], EmitsKeysMixin):
    """Variants share the operands; they differ in encoding and payload widths (manual widths imm16s, imm32s)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    opcode_space: Ref[OpcodeSpace]
    variants: list[FormVariant] = Field(min_length=1)
    fields: Collection[Keys[Name[CollectionScope], BitRange[int]], Annotated[Operand, operand_at(Place.FIELD)]] = Field(
        default_factory=lambda: Collection((), ())
    )
    payload: Collection[Keys[Name[CollectionScope], Slot], Annotated[Operand, operand_at(Place.PAYLOAD)]] = Field(
        default_factory=lambda: Collection((), ())
    )
    fixed: Collection[Name[CollectionScope], Annotated[Operand, operand_at(Place.FIXED)]] = Field(
        default_factory=lambda: Collection((), ())
    )
    implicit: Collection[Name[CollectionScope], Annotated[Operand, operand_at(Place.IMPLICIT)]] = Field(
        default_factory=lambda: Collection((), ())
    )
    syntax_order: list[LocalName[Operand]]
    overlaps: list[Overlap] = []
    sums: list[OperandSum] = []
    required_cpuid: list[Ref[CpuidField]] = []

    @model_validator(mode="before")
    @classmethod
    def _names_from_maps(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = {**data}
            for key in ("payload", "fixed", "implicit"):
                if key in data:
                    data[key] = named_operands(data[key])
        return data

    def bit_patterns(self) -> list[BitPattern]:
        return [variant.encoding for variant in self.variants]

    def operands(self) -> Iterator[Operand]:
        yield from self.fields
        yield from self.payload
        yield from self.fixed

    def operand(self, name: str) -> Operand | None:
        return next((operand for operand in self.operands() if operand.name == name), None)

    def widths(self, variant: FormVariant) -> dict[str, int]:
        """The bits of each field and payload operand in variant: a field's run in the encoding, a payload's bits."""
        widths = {operand.name: variant.encoding.run(letter).width for letter, operand in self.fields.labelled()}
        widths.update(variant.bits)
        return widths

    _origin: str = PrivateAttr(default="")
    _requirements: tuple[CpuidField, ...] = PrivateAttr(default=())

    @model_validator(mode="after")
    def _remember_origin(self, info: ValidationInfo) -> Form:
        context = validation(info)
        if context is not None:
            self._origin = context.origin
        return self

    @property
    def origin(self) -> str:
        """The path of the unit that declared this form; a unit may add forms to another's mnemonic (U-108)."""
        return self._origin

    @property
    def requirements(self) -> tuple[CpuidField, ...]:
        """Every CPUID predicate the form needs: the availability bits of its units and their dependencies, then the
        mnemonic's and the form's required_cpuid (U-101, U-189). The instruction kind sets it.
        """
        return self._requirements

    def require(self, fields: tuple[CpuidField, ...]) -> None:
        self._requirements = fields

    @model_validator(mode="after")
    def _check(self) -> Form:
        names = [operand.name for operand in self.operands()] + [operand.name for operand in self.implicit]
        if repeated := sorted({name for name in names if names.count(name) > 1}):
            raise ValueError(f"operand names repeat: {repeated}")
        sizes = [operand.name for operand in self.operands() if operand.sets_size]
        if len(sizes) > 1:
            raise ValueError(f"a form has at most one operation size, found {sizes}")
        payload = sorted(operand.name for operand in self.payload)
        for variant in self.variants:
            if sorted(variant.bits) != payload:
                raise ValueError(
                    f"variant {variant.encoding.text} gives bits for {sorted(variant.bits)}, not {payload}"
                )
        for operand in self.operands():
            operand.bind(self.operand)
        for operand in self.implicit:
            operand.bind(self.operand)
        for overlap in self.overlaps:
            overlap.bind(self.operand)
        for limit in self.sums:
            limit.bind(self.operand)
        for name in self.syntax_order:
            bind_name(name, self.operand, (Operand,), "an operand of this form")
        return self

    def check(self, where: str) -> None:
        """Encodings fit the opcode space, fields and payload widths fit their operands, syntax_order lists the list
        operands.

        syntax_order lists the operands written in the operand list, except those written inside another. Needs
        resolved references: a table operand's place comes from its table.
        """
        space = self.opcode_space.get()
        for variant in self.variants:
            space.check(variant.encoding, where)
            for letter, field in self.fields.labelled():
                field.check_field(letter, variant.encoding.run(letter).width, where)
            for name, bits in variant.bits.items():
                operand = self.payload.label(name)
                assert operand is not None
                operand.check_bits(bits, where)
        parts = {part.name for operand in self.operands() for part in operand.parts}
        listed = [o.name for o in self.operands() if o.syntax_place is SyntaxPlace.LIST and o.name not in parts]
        order = [name.name for name in self.syntax_order]
        if sorted(listed) != sorted(order):
            raise LoadError(f"{where}: syntax_order {order} must list exactly the operands {sorted(listed)}")

    def mnemonic_operand(self, where: str) -> TableOperand | None:
        """The operand written into the mnemonic (the condition of SETcc), if the form has one."""
        found = [operand for operand in self.operands() if operand.syntax_place is SyntaxPlace.MNEMONIC]
        if len(found) > 1:
            raise LoadError(f"{where}: one operand is written into the mnemonic, not {[o.name for o in found]}")
        if not found:
            return None
        if not isinstance(found[0], TableOperand):
            raise LoadError(f"{where}: {found[0].name} is written into the mnemonic but selects no table row")
        return found[0]

    def record(self, variant: FormVariant, eas: Mapping[str, EaChoice]) -> InstructionRecord:
        """The record of variant with eas giving the EA encoding of each EA operand by its name (Payload Order
        section): each extended descriptor, then each payload that an EA encoding selects, then the form's payloads,
        each group in the order that the form declares its operands. Needs resolved references.
        """
        offset = self.opcode_space.get().bytes
        fields = tuple(
            EaField(letter, operand.name, eas[operand.name])
            for letter, operand in self.fields.labelled()
            if operand.name in eas
        )
        descriptors: list[Descriptor] = []
        for found in fields:
            if found.choice.descriptor is not None:
                descriptors.append(Descriptor(found.operand, found.choice.descriptor, offset))
                offset += found.choice.descriptor.width // 8
        payloads: list[RecordPayload] = []
        for found in fields:
            if found.choice.payload_name is not None:
                payloads.append(RecordPayload(found.choice.payload_name, found.operand, found.choice.payload, offset))
                offset += found.choice.payload // 8
        for operand in self.payload:
            bits = variant.bits[operand.name]
            payloads.append(RecordPayload(operand.notation(bits), operand.name, bits, offset))
            offset += bits // 8
        return InstructionRecord(variant.encoding, fields, tuple(descriptors), tuple(payloads), offset)

    def opcode_key(self, variant: FormVariant, where: str) -> Pattern[OpcodePattern]:
        """The key in the opcode space, with the values each field allows. Needs resolved references."""
        allowed: dict[str, frozenset[int]] = {}
        for letter, operand in self.fields.labelled():
            values = operand.field_values(letter, variant.encoding.run(letter).width, where)
            if values is not None:
                allowed[letter] = values
        return Pattern(variant.encoding, allowed)

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(OpcodePattern, self.opcode_space.path, self.opcode_key(variant, where), where)
            for variant in self.variants
        ]
