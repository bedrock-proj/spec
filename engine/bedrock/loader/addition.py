"""Additions: files that add members, layout fields and member directories to another owner's declaration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import TypeAdapter, ValidationError

from bedrock.bits import BitPattern
from bedrock.bits.layout import LayoutMixin
from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext, Validation
from bedrock.loader.element import Addition, load_directory, member_type
from bedrock.loader.registration import register


def apply_additions(context: LoadContext) -> None:
    """Adds the members of each waiting addition to the collections of the same fields of its target."""
    pending, context.additions = context.additions, []
    for addition in pending:
        target = context.registry.get(addition.target)
        declaration = context.registry.get(addition.target.split("#", 1)[0])
        if target is None or not isinstance(declaration, addition.element):
            found = type(declaration).__name__ if target is not None else "nothing"
            raise LoadError(
                f"{addition.relative}: augments {addition.target}, {found}, not {addition.element.__name__}"
            )
        owner = context.registry.origin(target.path)
        if owner not in context.visible(addition.origin):
            unit, other = context.registry.get(addition.origin), context.registry.get(owner)
            raise LoadError(
                f"{addition.relative}: {addition.target} belongs to {other.name if other else owner}, "
                f"which {unit.name if unit else addition.origin} does not depend on"
            )
        _add(context, addition, target)


def _add(context: LoadContext, addition: Addition, target: Entity) -> None:
    children: dict[str, DirectoryLayout] = getattr(type(target), "children", {})
    fields = type(target).model_fields
    written = {key for key in addition.data if key not in ("name", "augments", "layout")}
    collections = {name for name in fields if _is_collection(fields[name].annotation)} - set(children)
    if "name" not in addition.data or written - collections:
        raise LoadError(f"{addition.relative}: an addition has name, augments, a layout and member collections only")
    if "layout" in addition.data:
        _add_layout(addition, target)
    for name, layout in children.items():
        if not context.exists(layout.listing_file(addition.directory)):
            continue
        source = load_directory(
            context, layout, addition.directory, member_type(fields[name].annotation), target.path, _At(addition)
        )
        for member in source:
            getattr(target, name).add(member, member.identity)
    for name in sorted(written):
        try:
            members: Collection[Any, Any] = TypeAdapter(fields[name].annotation).validate_python(
                addition.data[name], context=Validation(context, addition.origin)
            )
        except ValidationError as error:
            raise LoadError(f"{addition.relative}: {error}") from None
        collection = getattr(target, name)
        for label, member in zip(members.labels(), members, strict=True):
            collection.add(member, label)
            if isinstance(member, Entity):
                register(context, member, collection.member_path(member.identity), addition.origin)
            else:
                context.added[id(member)] = addition.origin


def _add_layout(addition: Addition, target: Entity) -> None:
    """The letters of the addition's layout take reserved bits of the target's own layout. Its other bits are _."""
    if not isinstance(target, LayoutMixin) or target.layout is None:
        raise LoadError(f"{addition.relative}: {target.path} has no layout of its own to add fields to")
    try:
        added = BitPattern.parse(addition.data["layout"])
    except ValueError as error:
        raise LoadError(f"{addition.relative}: {error}") from None
    layout = target.layout
    if added.width != layout.width or added.fixed_mask:
        raise LoadError(f"{addition.relative}: the layout is {layout.width} bits of field letters and _")
    bits = list(layout.text)
    for run in added.runs:
        if run.letter in layout.letters:
            raise LoadError(f"{addition.relative}: {target.path} already has the field letter {run.letter}")
        if layout.reserved_mask & run.mask != run.mask:
            raise LoadError(f"{addition.relative}: bits {run.msb}..{run.lsb} of {target.path} are not reserved")
        for position in range(run.lsb, run.msb + 1):
            bits[layout.width - 1 - position] = run.letter
    target.layout = BitPattern.parse("".join(bits))


@dataclass
class _At:
    """The parent of members an addition loads: they register under the target but belong to the adding owner."""

    addition: Addition

    @property
    def path(self) -> str:
        return self.addition.origin


def _is_collection(annotation: Any) -> bool:
    return getattr(annotation, "__origin__", None) is Collection or annotation is Collection
