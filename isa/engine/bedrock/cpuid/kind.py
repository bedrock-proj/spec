"""Loading CPUID declarations.

The base declares cpuid/classes/<class>/leaves/<leaf>/indices/. An extension declares only cpuid/indices/, the
indices of its own discovery leaf, whose number comes from its extension-directory bit.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.collection import Collection
from bedrock.cpuid.cpuid_class import EXTENSION_CLASS, EXTENSION_DIRECTORY_LEAF, CpuidClass
from bedrock.cpuid.field import CpuidFieldKind
from bedrock.cpuid.index import CpuidIndex
from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.loader.listing import read_listing
from bedrock.unit import Unit


@dataclass
class CpuidContent:
    classes: Collection[Name, CpuidClass]
    indices: Collection[Name, CpuidIndex]


def _members(context: LoadContext, directory: str, noun: str) -> list[tuple[str, str]]:
    """(member directory, member file) of a collection directory; empty when it has no listing."""
    listing = f"{directory}/{noun}.yaml"
    if not context.exists(listing):
        return []
    members = []
    for element in read_listing(context.read(listing), listing):
        relative = f"{directory}/{element}/{noun}.yaml"
        if not context.exists(relative):
            raise LoadError(f"{listing}: {relative} for member {element} does not exist")
        members.append((f"{directory}/{element}", relative))
    return members


def _indices(context: LoadContext, directory: str, path: str) -> list[CpuidIndex]:
    indices = []
    for _, relative in _members(context, directory, "index"):
        index = context.validate(CpuidIndex, context.read(relative), relative)
        context.registry.add(index, f"{path}/indices/{index.name}")
        for field in index.fields:
            context.registry.add(field, f"{index.path}#{field.name}")
        indices.append(index)
    return indices


class CpuidKind(Kind[Unit]):
    slot = "cpuid"

    def load(self, context: LoadContext, unit: Unit) -> CpuidContent | None:
        directory = f"{unit.root}/cpuid"
        classes = []
        for class_directory, relative in _members(context, f"{directory}/classes", "class"):
            item = context.validate(CpuidClass, context.read(relative), relative)
            context.registry.add(item, f"{unit.path}/cpuid/classes/{item.name}")
            for leaf_directory, leaf_file in _members(context, f"{class_directory}/leaves", "leaf"):
                leaf = context.validate(CpuidLeaf, context.read(leaf_file), leaf_file)
                context.registry.add(leaf, f"{item.path}/leaves/{leaf.name}")
                leaf._indices = _indices(context, f"{leaf_directory}/indices", leaf.path)
                item._leaves.append(leaf)
            classes.append(item)
        indices = _indices(context, f"{directory}/indices", f"{unit.path}/cpuid")
        if unit.cpuid is None and indices:
            raise LoadError(f"{directory}/indices: only an extension has the indices of its own discovery leaf")
        if unit.cpuid is not None and classes:
            raise LoadError(f"{directory}/classes: an extension declares no classes or leaves")
        if not classes and not indices:
            return None
        return CpuidContent(
            Collection(tuple(classes), tuple(item.name for item in classes)),
            Collection(tuple(indices), tuple(index.name for index in indices)),
        )

    def check(self, context: LoadContext, unit: Unit, content: CpuidContent) -> None:
        for item in content.classes:
            context.spaces["CpuidClass"].add(Number(item.value, item.value), item.path)
            for leaf in item.leaves:
                context.spaces[f"CpuidLeaf[{item.path}]"].add(Number(leaf.leaf, leaf.leaf), leaf.path)
                _check_indices(context, leaf.indices, leaf.path)
        if content.classes:
            _check_generated(context, content)
        _check_indices(context, content.indices, f"{unit.path}/cpuid")


def _check_indices(context: LoadContext, indices: tuple[CpuidIndex, ...], leaf_path: str) -> None:
    for index in indices:
        context.spaces[f"CpuidIndex[{leaf_path}]"].add(Number(index.low, index.high), index.path)
        for letter, field in index.fields.labelled():
            if field.kind is CpuidFieldKind.PREDICATE and index.layout.run(letter).width != 1:
                raise LoadError(f"{index.path}#{field.name}: a predicate is one bit")


def _check_generated(context: LoadContext, content: CpuidContent) -> None:
    """Extension discovery leaves and extension-directory indices come from the extensions' cpuid bits."""
    extension_class = next((item for item in content.classes if item.value == EXTENSION_CLASS), None)
    extensions = [entity for entity in context.registry if isinstance(entity, Unit) and entity.cpuid is not None]
    if extension_class is None:
        if extensions:
            raise LoadError(f"{extensions[0].path}: no CPUID class {EXTENSION_CLASS} holds its discovery leaf")
        return
    directory = next((leaf for leaf in extension_class.leaves if leaf.leaf == EXTENSION_DIRECTORY_LEAF), None)
    if directory is None:
        raise LoadError(f"{extension_class.path}: leaf {EXTENSION_DIRECTORY_LEAF} is the extension directory")
    for number in sorted({unit.cpuid.index for unit in extensions}):
        context.spaces[f"CpuidIndex[{directory.path}]"].add(Number(number, number), "generated extension directory")
    for unit in extensions:
        leaf = unit.cpuid.leaf
        context.spaces[f"CpuidLeaf[{extension_class.path}]"].add(Number(leaf, leaf), f"{unit.path} discovery leaf")


KIND = CpuidKind()
