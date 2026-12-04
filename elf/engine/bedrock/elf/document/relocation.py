"""The relocation tables: the calculation vocabulary, the relocation types and where each relocation is used."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.elf.relocation import Relocation
from bedrock.elf.relocation.calculation import VOCABULARY, Value
from bedrock.elf.relocation.words import RelocationWords
from bedrock.entity import Entity
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape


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


def types(render: Render, relocations: Collection[Any, Relocation], words: RelocationWords) -> str:
    rows = [
        (relocation, _field(relocation, words), _overflow(relocation, words), relocation.calculation.latex())
        for relocation in relocations
    ]
    return render.template("relocation_types.tex.j2", rows=rows)


def use(render: Render, relocations: Collection[Any, Relocation], words: RelocationWords) -> str:
    rows = [
        (relocation, "; ".join(place.name(words.places, _name) for place in relocation.places) or "none")
        for relocation in relocations
    ]
    return render.template("relocation_use.tex.j2", rows=rows)


def _name(entity: Entity) -> str:
    return code(entity.name)


def _field(relocation: Relocation, words: RelocationWords) -> str:
    """The width of the field and, for a field that holds a number of bits, its signedness; none without a field."""
    if relocation.bits == 0:
        return "none"
    width = escape(words.widths.name(relocation.bits))
    if not isinstance(relocation.bits, int) or relocation.overflow is None:
        return width
    return f"{width} {'signed' if relocation.signed else 'unsigned'}"


def _overflow(relocation: Relocation, words: RelocationWords) -> str:
    if relocation.overflow is None:
        return "none"
    return escape(words.overflows[relocation.overflow].description)
