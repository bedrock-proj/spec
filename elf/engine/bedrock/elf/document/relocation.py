"""The relocation tables: the calculation vocabulary, the relocation types and where each relocation is used."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.elf.relocation import Overflow, Relocation
from bedrock.elf.relocation.calculation import VOCABULARY, Value
from bedrock.elf.relocation.place import (
    SYMBOL_SIZE,
    ULEB128,
    DataPlace,
    FormPlace,
    InstructionPlace,
    OperandPlace,
    Place,
    RelocationPlace,
)
from bedrock.generator.document import Render
from bedrock.generator.latex import escape
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand

OPERAND_NAMES = {ImmediateOperand: "immediate operand", RelativeTargetOperand: "target operand"}


def vocabulary(render: Render, relocations: Collection[Any, Relocation]) -> str:
    """Each name of the calculation vocabulary, as a calculation shows it, and its meaning."""
    rows = []
    for word in VOCABULARY:
        if word.arguments is None:
            shown = Value(word.name).latex()
        else:
            arguments = ", ".join(Value(argument).latex() for argument in word.arguments)
            shown = r"\operatorname{" + word.name.replace("_", r"\_") + "}(" + arguments + ")"
        rows.append((shown, word.meaning))
    return render.template("relocation_vocabulary.tex.j2", rows=rows)


def types(render: Render, relocations: Collection[Any, Relocation]) -> str:
    rows = [
        (relocation, _field(relocation), _overflow(relocation), relocation.calculation.latex())
        for relocation in relocations
    ]
    return render.template("relocation_types.tex.j2", rows=rows)


def use(render: Render, relocations: Collection[Any, Relocation]) -> str:
    rows = [
        (relocation, "; ".join(_place(place) for place in relocation.places) or "none") for relocation in relocations
    ]
    return render.template("relocation_use.tex.j2", rows=rows)


def _field(relocation: Relocation) -> str:
    if relocation.bits == SYMBOL_SIZE:
        return "size of the symbol"
    if relocation.bits == ULEB128:
        return "ULEB128"
    if relocation.bits == 0:
        return "none"
    if relocation.overflow is None:
        return f"{relocation.bits} bits"
    return f"{relocation.bits}-bit {'signed' if relocation.signed else 'unsigned'}"


def _overflow(relocation: Relocation) -> str:
    return {Overflow.CHECK: "error", Overflow.WRAP: "wraps", None: "none"}[relocation.overflow]


def _place(place: Place) -> str:
    if isinstance(place, DataPlace):
        return "data word"
    if isinstance(place, OperandPlace):
        name = OPERAND_NAMES[place.operand]
        if not place.instructions:
            return f"{name} of any instruction"
        names = ", ".join(rf"\texttt{{{escape(ref.get().name)}}}" for ref in place.instructions)
        return f"{name} of {names}"
    if isinstance(place, FormPlace):
        return rf"\texttt{{{escape(place.form.get().name)}}} payload"
    if isinstance(place, InstructionPlace):
        return rf"\texttt{{{escape(place.instruction.get().name)}}} instruction"
    if isinstance(place, RelocationPlace):
        return "place of the relocation that it marks"
    raise TypeError(place)
