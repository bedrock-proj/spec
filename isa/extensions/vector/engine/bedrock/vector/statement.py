"""VECTOR's part of the assembler: how a line writes the per-element address of VGATHER and VSCATTER and its
displacement.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from bedrock.ea.address import ADDRESS_BITS
from bedrock.instruction.operand import Operand
from bedrock.local_name import LocalName
from bedrock.statement.line import Hole, Part, Token, ToOperand
from bedrock.statement.operand import spelled
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import Integers, field_integers
from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand


@spelled.register
def _address(operand: AddressOperand, writing: Writing) -> Sequence[Spelled]:
    """[base + stride], [base + index * scale + displacement] or [index], with each part as its operand writes it. A
    displacement that takes 0 may also be left out with its +.
    """
    terms = [_part(operand, part, writing) for part in (operand.base, operand.stride) if part is not None]
    if operand.index is not None:
        index = _part(operand, operand.index, writing)
        if operand.scaled:
            width = operand.value_bits(writing.size, writing.where)
            scale = Integers.point(width // 8) if isinstance(width, int) else Integers.known()
            index = (*index, Token("*"), Hole(scale, (operand.name,)))
        terms.append(index)
    head = [part for position, term in enumerate(terms) for part in ((Token("+"),) if position else ()) + term]
    if operand.displacement is None:
        return [Spelled((Token("["), *head, Token("]")))]
    (displacement,) = _part(operand, operand.displacement, writing)
    assert isinstance(displacement, Hole) and isinstance(displacement.values, Integers)
    found = [Spelled((Token("["), *head, Token("+"), displacement, Token("]")))]
    if 0 in displacement.values:
        found.append(Spelled((Token("["), *head, Token("]"))))
    return found


def _part(operand: AddressOperand, part: LocalName[Operand], writing: Writing) -> tuple[Part, ...]:
    """How the part's operand writes itself, its places owned by the address too."""
    (found,) = spelled(part.get(), writing)
    return tuple(
        replace(item, owners=(*item.owners, operand.name)) if isinstance(item, Hole) else item for item in found.parts
    )


@spelled.register
def _displacement(operand: DisplacementOperand, writing: Writing) -> Sequence[Spelled]:
    """An expression at width 64, as every displacement."""
    values = field_integers(writing.bits[operand.name], operand.value_signed(), ADDRESS_BITS, None, unknown=True)
    return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]
