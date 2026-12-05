"""Assembly syntax structure, value-table syntax placement, and mnemonic aliases (D7, U-110)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from itertools import product

from pydantic import BaseModel, ConfigDict, Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed.size import FixedSizeOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.size import Size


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


def integer_name(prefix: str, bits: int | None, *, signed: bool = False) -> str:
    """Return the architectural integer placeholder token for an immediate/payload width."""
    suffix = "s" if signed else ""
    if bits is None:
        return f"{prefix}{suffix}"
    return f"{prefix}{bits}{suffix}"


def form_spellings(
    instruction_name: str,
    aliases: tuple[MnemonicAlias, ...],
    operands_by_name: Mapping[str, Operand],
    where: str,
    widths: Mapping[str, int] | None = None,
) -> tuple[tuple[Size | None, dict[str, dict[str, int]]], ...]:
    """Expand valid `(size, {spelling: {operand_name: encoded_value}})` groups for one form. With `widths`, the field
    widths of one variant, only the values that those fields can encode are expanded.
    """
    operands = list(operands_by_name.values())

    def bits(operand: Operand) -> int | None:
        return None if widths is None else widths[operand.name]

    size_op = next((op for op in operands if isinstance(op, (SizeOperand, FixedSizeOperand))), None)
    if isinstance(size_op, SizeOperand):
        sizes: tuple[Size | None, ...] = size_op.allowed_sizes(bits(size_op), where=where)
    elif isinstance(size_op, FixedSizeOperand):
        sizes = (size_op.target.target,)
    else:
        sizes = (None,)

    table_ops = [op for op in operands if isinstance(op, TableOperand)]
    mnemonic_op = next((op for op in table_ops if op.syntax_place == SyntaxPlace.MNEMONIC), None)
    if mnemonic_op is None:
        base_spellings: dict[str, dict[str, int]] = {instruction_name: {}}
    else:
        mn_values = mnemonic_op.table.target.values
        base_spellings = {
            instruction_name.replace(mnemonic_op.name, name): {mnemonic_op.name: mn_values[name]}
            for name in mnemonic_op.allowed_names(bits(mnemonic_op), where=where)
        }
        for alias in aliases:
            base_spellings[alias.name] = {mnemonic_op.name: mn_values[alias.value]}

    order_ops = [op for op in table_ops if op.syntax_place == SyntaxPlace.ORDER]
    result: list[tuple[Size | None, dict[str, dict[str, int]]]] = []
    for size in sizes:
        pieces: list[list[tuple[str, dict[str, int]]]] = []
        if isinstance(size_op, SizeOperand):
            assert size is not None
            pieces.append([(f".{size.identity}", {size_op.name: size_op.table.target.values[size.identity]})])
        elif isinstance(size_op, FixedSizeOperand):
            assert size is not None
            pieces.append([(f".{size.identity}", {})])
        for ord_op in order_ops:
            ord_values = ord_op.table.target.values
            pieces.append(
                [
                    (f"/{name}", {ord_op.name: ord_values[name]})
                    for name in ord_op.allowed_names(bits(ord_op), where=where)
                ]
            )
        spellings = {
            base_name + "".join(text for text, _ in chosen): base_vals
            | {k: v for _, vals in chosen for k, v in vals.items()}
            for base_name, base_vals in base_spellings.items()
            for chosen in product(*pieces)
        }
        result.append((size, spellings))
    return tuple(result)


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
