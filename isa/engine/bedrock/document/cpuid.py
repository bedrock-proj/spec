"""CPUID: the query selector, the class and leaf directory, each declared leaf, and each extension's discovery leaf
(manual chapter 16).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.bits import BitPattern
from bedrock.bits.field import BitField
from bedrock.collection import Collection
from bedrock.cpuid.cpuid_class import CpuidClass
from bedrock.cpuid.cpuid_class.extension import ExtensionClass
from bedrock.cpuid.fixed_field import SELECTOR, FixedField
from bedrock.cpuid.index import CpuidIndex
from bedrock.cpuid.kind import CPUID_CLASSES, CPUID_INDICES
from bedrock.cpuid.leaf import InformationLeaf
from bedrock.document.layout import Caption, render_layout
from bedrock.generator.document import Render
from bedrock.generator.latex import escape, label
from bedrock.instruction import Instruction
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.path import last_name
from bedrock.register import Register
from bedrock.unit import ExtensionUnit
from bedrock.value_set import ValueRange

UNAVAILABLE = "isa/event/classes/EXCEPTION/UNAVAILABLE_INSTRUCTION_EXTENSION"


@dataclass(frozen=True)
class Leaf:
    """A leaf as the reference shows it: a declared leaf, or an extension's discovery leaf, which has no declaration
    of its own.
    """

    name: str
    anchor: str | None
    class_value: int
    number: int
    header: tuple[FixedField, ...]
    indices: list[CpuidIndex]
    # Whether the specification keeps the leaf without adopting it: a declared leaf's own mark, or its extension's.
    tbd: bool

    @property
    def selector(self) -> int:
        return (self.class_value << 32) | (self.number << 16)


def selector(render: Render, classes: Collection[Any, CpuidClass]) -> str:
    """The query selector format (manual Figure 16-1)."""
    return fixed_layout(render, Caption("Selector", "Selector", " "), SELECTOR)


def classes(render: Render, declared: Collection[Any, CpuidClass]) -> str:
    """Every declared class: its value, its name and what it holds."""
    return render.template("cpuid_classes.tex.j2", classes=list(declared))


def directory(render: Render, classes: Collection[Any, CpuidClass]) -> str:
    """Every declared leaf of every class (manual Table 16-3)."""
    rows = [(item, leaf, index_span(leaf.indices)) for item in classes for leaf in item.leaves]
    return render.template("cpuid_directory.tex.j2", rows=rows)


def leaves(render: Render, classes: Collection[Any, CpuidClass], spec: IsaSpec) -> str:
    """Each declared leaf of each class, in class and leaf order."""
    meanings = field_meanings(spec)
    parts = []
    for item in classes:
        for leaf in item.leaves:
            shown = Leaf(leaf.name, leaf.path, item.value, leaf.leaf, leaf.header, list(leaf.indices), leaf.tbd)
            parts.append(_leaf(render, shown, leaf.description, render.prose(leaf), meanings))
    return "\n".join(parts)


def discovery(render: Render, unit: ExtensionUnit, spec: IsaSpec) -> str:
    """The discovery leaf an extension owns in the extension class (manual 16.6): its number comes from the
    extension's availability bit.
    """
    classes = spec.base.content(CPUID_CLASSES)
    assert classes is not None, "the base declares the CPUID classes"
    extension = next(item for item in classes if isinstance(item, ExtensionClass))
    number = extension.directory().discovery_leaves()[unit.availability.path]
    indices = unit.content(CPUID_INDICES)
    shown = Leaf(
        f"{unit.name} Discovery", None, extension.value, number, InformationLeaf.header, list(indices or ()), unit.tbd
    )
    return _leaf(render, shown, None, [], field_meanings(spec), heading=False)


def _leaf(
    render: Render,
    leaf: Leaf,
    description: str | None,
    prose: list[str],
    meanings: dict[str, str],
    heading: bool = True,
) -> str:
    """A leaf: its selector, its index table and each index. A part of the document that already heads the leaf
    renders it without heading.
    """
    indices = [
        (
            index,
            index_text(index.index),
            render_layout(
                render,
                Caption(f"{leaf.name} Leaf, {index.name} Index", index.name),
                index.layout,
                dict(index.fields.labelled()),
                meanings={
                    letter: meanings[field.path] for letter, field in index.fields.labelled() if field.path in meanings
                },
            ),
        )
        for index in leaf.indices
        if index.layout is not None
    ]
    return render.template(
        "cpuid_leaf.tex.j2",
        heading=heading,
        leaf=leaf,
        description=description,
        prose=prose,
        header=fixed_layout(render, Caption(f"{leaf.name} Leaf, HEADER Index", "HEADER"), leaf.header),
        indices=indices,
        index_prose={index.path: render.prose(index) for index in leaf.indices},
    )


def field_meanings(spec: IsaSpec) -> dict[str, str]:
    """What a CPUID field table shows after a field's description. A feature predicate shows what a set and a clear
    bit mean (the Intel SDM and Arm ARM state both values). An extension's availability bit makes the whole extension
    available; another predicate makes the instructions or forms whose required CPUID names it usable, and a
    register's availability predicate says whether that register is implemented. A number field shows the range of
    values it declares, or the value this specification fixes for it.
    """
    unavailable = reference(UNAVAILABLE)
    meanings: dict[str, str] = {}
    for unit in spec.extensions:
        field = unit.availability.get()
        name = reference(unit.path, unit.name)
        needs = [reference(depend.path, depend.get().name) for depend in unit.depends]
        also = f" It also needs {words(needs)}." if needs else ""
        meanings[field.path] = (
            f"{escape(field.description)}\\newline 1: the {name} extension is available.{also}"
            f"\\newline 0: nothing that {name} defines is available, and its instructions raise {unavailable}."
        )
    whole: dict[str, list[Instruction]] = {}
    some: dict[str, list[Instruction]] = {}
    for unit in spec.units:
        for instruction in unit.content(INSTRUCTIONS) or ():
            for required in instruction.required_cpuid:
                whole.setdefault(required.path, []).append(instruction)
            for form in instruction.forms:
                for required in form.required_cpuid:
                    if instruction not in some.setdefault(required.path, []):
                        some[required.path].append(instruction)
    for path in {*whole, *some}:
        feature = spec.registry.get(path)
        assert isinstance(feature, BitField), "required_cpuid names CPUID fields"
        usable = []
        if path in whole:
            usable.append(words([reference(item.path, item.name) for item in whole[path]]))
        if path in some:
            usable.append(
                "the forms of " + words([reference(item.path, item.name) for item in some[path]]) + " that need it"
            )
        named = ", and ".join(usable)
        meanings[path] = (
            f"{escape(feature.description)}\\newline 1: {named} can be used.\\newline 0: these raise {unavailable}."
        )
    for register in spec.registry.all(Register):
        if register.availability is not None:
            present = register.availability.get()
            name = reference(register.path, register.name)
            meanings[present.path] = (
                f"{escape(present.description)}\\newline 1: {name} is implemented."
                f"\\newline 0: {name} is not implemented."
            )
    for index in spec.registry.all(CpuidIndex):
        for number in index.fields:
            if (declared := index.values(number)) is not None:
                values = f"Values: {declared.start} through {declared.end}."
            elif number.value is not None:
                values = f"Value: {number.value}."
            else:
                continue
            meanings[number.path] = f"{escape(number.description)}\\newline {values}"
    return meanings


def reference(path: str, name: str | None = None) -> str:
    shown = last_name(path) if name is None else name
    return f"\\BedrockLink{{{label(path)}}}{{\\texttt{{{escape(shown)}}}}}"


def words(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def fixed_layout(render: Render, owner: Caption, fields: tuple[FixedField, ...]) -> str:
    """A 64-bit layout the engine defines: its diagram and field table, with no link targets."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    bits = ["_"] * CpuidIndex.result_bits
    named: dict[str, BitField] = {}
    for letter, field in zip(letters, fields, strict=False):
        for bit in range(field.lsb, field.msb + 1):
            bits[CpuidIndex.result_bits - 1 - bit] = letter
        named[letter] = BitField(name=field.name, description=field.description)
    return render_layout(render, owner, BitPattern.parse("".join(bits)), named, anchored=False)


def index_text(index: int | ValueRange) -> str:
    if isinstance(index, int):
        return f"0x{index:04X}"
    return f"0x{index.start:04X}--0x{index.end:04X}"


def index_span(indices: Collection[Any, CpuidIndex]) -> str:
    """The indices a leaf defines, from its header at 0 (manual Table 16-3)."""
    ends = [index.span.end for index in indices]
    top = max(ends, default=0)
    return "0x0000" if top == 0 else f"0x0000--0x{top:04X}"
