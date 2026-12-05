"""VECTOR's part of the assembler: how a line writes the per-element address of VGATHER and VSCATTER and its
displacement.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from bedrock.assembler.expression import Integers, field_integers
from bedrock.assembler.extension import (
    Hole,
    OperandSpelling,
    Part,
    SpellContext,
    Spelled,
    Token,
    ToOperand,
    Writing,
)
from bedrock.instruction.operand import Operand
from bedrock.vector.instruction.operand.address import AddressOperand
from bedrock.vector.instruction.operand.displacement import DisplacementOperand


class AddressSpelling(OperandSpelling[AddressOperand]):
    """`[base + stride]`, `[base + index * scale + displacement]` or `[index]`, each part as its operand writes it.
    A displacement that takes 0 may also be left out with its `+`.
    """

    operand_type = AddressOperand

    def spelled(self, operand: AddressOperand, writing: Writing, host: SpellContext) -> Sequence[Spelled]:
        terms = [
            _part(operand, part.target, writing, host) for part in (operand.base, operand.stride) if part is not None
        ]
        if operand.index is not None:
            index = _part(operand, operand.index.target, writing, host)
            if operand.scaled:
                scale = operand.resolve_scale(writing.operands, writing.size, writing.where)
                index = (*index, Token("*"), host.scale_part(scale, (operand.name,)))
            terms.append(index)
        head = [part for position, term in enumerate(terms) for part in ((Token("+"),) if position else ()) + term]
        if operand.displacement is None:
            return [Spelled((Token("["), *head, Token("]")))]
        (displacement,) = _part(operand, operand.displacement.target, writing, host)
        assert isinstance(displacement, Hole) and isinstance(displacement.values, Integers)
        found = [Spelled((Token("["), *head, Token("+"), displacement, Token("]")))]
        if 0 in displacement.values:
            found.append(Spelled((Token("["), *head, Token("]"))))
        return found

    def parts(self, operand: AddressOperand) -> tuple[Operand, ...]:
        return tuple(part.target for part in operand.parts)


class DisplacementSpelling(OperandSpelling[DisplacementOperand]):
    """An expression at the address width, as every displacement."""

    operand_type = DisplacementOperand

    def spelled(self, operand: DisplacementOperand, writing: Writing, host: SpellContext) -> Sequence[Spelled]:
        values = field_integers(writing.bits[operand.name], operand.signed, host.address_bits, None, unknown=True)
        return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]


def _part(address: AddressOperand, part: Operand, writing: Writing, host: SpellContext) -> tuple[Part, ...]:
    """How the operand `part` writes itself, with the address also owning its places."""
    (found,) = host.spell_operand(part, writing)
    return tuple(
        replace(item, owners=(*item.owners, address.name)) if isinstance(item, Hole) else item for item in found.parts
    )
