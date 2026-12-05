"""The page permissions of a loadable segment (U-160): the leaf descriptor that the flags of each accepted PT_LOAD
select. A loader rejects every other combination of flags.
"""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.reference import Ref
from bedrock.declaration.tex_text import TexText
from bedrock.layout.field import Field
from bedrock.page_table import Descriptor
from bedrock.specification import Isa
from bedrock.value_table import Row

type Flag = Literal["PF_R", "PF_W", "PF_X"]


class PermissionMapping(BaseModel):
    """The leaf descriptor that the flags of an accepted PT_LOAD select: its AM value and the fields set to 1."""

    model_config = ConfigDict(extra="forbid")

    flags: tuple[Flag, ...] = PydanticField(min_length=1)
    am: Ref[Row]
    set: tuple[Ref[Field], ...] = PydanticField(min_length=1)
    description: TexText = PydanticField(min_length=1)

    def check(self, isa: Isa, where: str) -> None:
        """The fields are of one descriptor, and the AM value is a row of the value table of a field of that
        descriptor. Needs resolved references.
        """
        owners = {ref.path.parent for ref in self.set}
        owner = owners.pop() if len(owners) == 1 else None
        descriptor = isa.get(owner) if owner is not None else None
        if not isinstance(descriptor, Descriptor):
            raise LoadError(f"{where}: the fields {[str(ref.path) for ref in self.set]} are not of one descriptor")
        table_path = self.am.path.parent
        table = isa.get(table_path) if table_path is not None else None
        if descriptor.layout is None or not any(
            field.values is not None and field.values.target is table for field in descriptor.layout.fields
        ):
            raise LoadError(f"{where}: {self.am.path} is not a value of a field of {descriptor.path}")


class SegmentPermissions(Entity):
    """The flags of each PT_LOAD a loader accepts and the leaf descriptor they select."""

    mappings: tuple[PermissionMapping, ...] = PydanticField(min_length=1)

    @model_validator(mode="after")
    def _once(self) -> Self:
        combinations = [frozenset(mapping.flags) for mapping in self.mappings]
        if len(set(combinations)) != len(combinations):
            raise ValueError("a combination of flags has one mapping")
        return self

    def check(self, isa: Isa) -> None:
        """Check each mapping against the page table. Needs resolved references."""
        for mapping in self.mappings:
            mapping.check(isa, str(self.path))


SEGMENT_PERMISSIONS: Kind[SegmentPermissions] = Kind(
    model=SegmentPermissions, file="segment_permissions.yaml", required=True
)
