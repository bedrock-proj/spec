"""Assembly syntax structure, value-table syntax placement, and mnemonic aliases (D7, U-110)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed.size import FixedSizeOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand


class SyntaxPlace(StrEnum):
    """Where a `ValueTable` operand appears in instruction assembly syntax."""

    LIST = "list"
    MNEMONIC = "mnemonic"
    ORDER = "order"


class MnemonicAlias(BaseModel):
    """Alternative assembly mnemonic bound to a fixed condition/table value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    value: str = Field(min_length=1)


class SyntaxLine(BaseModel):
    """Derived assembly syntax structure of one instruction form (D7)."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    mnemonic: str = Field(min_length=1)
    size_operand: SizeOperand | FixedSizeOperand | None = None
    mnemonic_tables: tuple[TableOperand, ...] = ()
    order_tables: tuple[TableOperand, ...] = ()
    operands: tuple[Operand, ...] = ()
    aliases: tuple[MnemonicAlias, ...] = ()


def integer_name(bits: int | None, *, signed: bool = False) -> str:
    """Return the architectural integer placeholder token for an immediate/payload width."""
    prefix = "s" if signed else "u"
    if bits is None:
        return f"{prefix}imm"
    return f"{prefix}{bits}"


def build_syntax_line(
    mnemonic: str,
    syntax_order: tuple[str, ...],
    operands_by_name: Mapping[str, Operand],
    aliases: tuple[MnemonicAlias, ...],
) -> SyntaxLine:
    """Derive a form's `SyntaxLine` from its declared operands, syntax order, and aliases."""
    size_op = next(
        (op for op in operands_by_name.values() if isinstance(op, (SizeOperand, FixedSizeOperand))),
        None,
    )
    table_ops = [op for op in operands_by_name.values() if isinstance(op, TableOperand)]
    mnemonic_tables = tuple(op for op in table_ops if op.syntax_place == SyntaxPlace.MNEMONIC)
    order_tables = tuple(op for op in table_ops if op.syntax_place == SyntaxPlace.ORDER)
    ordered_operands = tuple(operands_by_name[name] for name in syntax_order)
    return SyntaxLine(
        mnemonic=mnemonic,
        size_operand=size_op,
        mnemonic_tables=mnemonic_tables,
        order_tables=order_tables,
        operands=ordered_operands,
        aliases=aliases,
    )
