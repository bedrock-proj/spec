"""Named operand sizes and size selector sets (`size.yaml`, D5, D15)."""

from __future__ import annotations

from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.key.name import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec, load_file

# Universal byte size in bits (D15: the only width constant allowed in engine code).
BYTE = 8


class Size(Entity):
    """Named architectural operand width in bytes (e.g., Byte, Word, Long, Quad)."""

    title: str = Field(min_length=1)
    bytes: int = Field(gt=0)

    @property
    def bits(self) -> int:
        return self.bytes * BYTE

    @property
    def is_architectural_name(self) -> bool:
        return True


class SizeCode(BaseModel):
    """One selector encoding entry inside a `SizeSet`."""

    model_config = ConfigDict(extra="forbid")

    size: Ref[Size]
    value: int = Field(ge=0)


class SizeSet(Entity):
    """Named table mapping selector integers to `Size` declarations."""

    rows: tuple[SizeCode, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_entries(self) -> Self:
        seen_values: set[int] = set()
        seen_sizes: set[Path] = set()
        for row in self.rows:
            if row.value in seen_values:
                raise ValueError(f"duplicate encoding value {row.value} in size set {self.name!r}")
            seen_values.add(row.value)
            if row.size.path in seen_sizes:
                raise ValueError(f"duplicate size {row.size.path} in size set {self.name!r}")
            seen_sizes.add(row.size.path)
        return self

    @property
    def width(self) -> int:
        max_value = max(row.value for row in self.rows)
        return max(1, max_value.bit_length())

    @property
    def values(self) -> dict[str, int]:
        return {row.size.target.identity: row.value for row in self.rows}

    @property
    def is_architectural_name(self) -> bool:
        return True


def _build_collection_from_mapping[E: Entity](
    raw: object,
    *,
    kind_cls: type[E],
    section: str,
    as_rows: bool = False,
) -> Collection[Name, E]:
    if raw is None:
        return Collection(Path.parse(section), kind_cls)
    if not isinstance(raw, dict):
        raise ValueError(f"{section} must be a YAML mapping")
    collection: Collection[Name, E] = Collection(Path.parse(section), kind_cls)
    for key, body in raw.items():
        if as_rows:
            if not isinstance(body, list):
                raise ValueError(f"size set {key!r} must be a list of {{size, value}} entries")
            payload: dict[str, Any] = {"name": key, "rows": body}
        else:
            if not isinstance(body, dict):
                raise ValueError(f"size entry {key!r} must be a mapping")
            payload = {"name": key, **body}
        member = kind_cls.model_validate(payload)
        member.bind_location(Path.parse(section).child(member.identity), "size.yaml", Path.parse("isa"))
        collection.add(member, Name(member.identity))
    return collection


def _parse_tables_payload(data: object, size_model: type[Size]) -> object:
    if not isinstance(data, dict) or isinstance(data.get("sizes"), Collection):
        return data
    updated = dict(data)
    if "name" not in updated:
        updated["name"] = "size"
    updated["sizes"] = _build_collection_from_mapping(data.get("sizes"), kind_cls=size_model, section="sizes")
    updated["sets"] = _build_collection_from_mapping(
        data.get("sets"), kind_cls=SizeSet, section="sets", as_rows=True
    )
    return updated


class SizeDeclaration(Entity):
    """Container declaration loaded from `<unit>/size.yaml` holding `Size`s and `SizeSet`s."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    sizes: Collection[Name, Size]
    sets: Collection[Name, SizeSet]

    @classmethod
    def with_size_model(cls, size_model: type[Size]) -> type[SizeDeclaration]:
        """Return a `SizeDeclaration` validator parsing each `sizes` entry with `size_model`."""

        class _UnitSizeDeclaration(SizeDeclaration):
            @model_validator(mode="before")
            @classmethod
            def _parse_tables(cls, data: object) -> object:
                return _parse_tables_payload(data, size_model)

        return _UnitSizeDeclaration

    @model_validator(mode="before")
    @classmethod
    def _parse_default_tables(cls, data: object) -> object:
        return _parse_tables_payload(data, Size)

    def register_members(self, spec: Spec) -> None:
        """Bind every `Size` and `SizeSet` as `#<identity>` under this declaration."""
        for size in self.sizes:
            size.bind_location(self.path.member(size.identity), self.source_file, self.owner_path)
            spec.register(size)
        for size_set in self.sets:
            size_set.bind_location(self.path.member(size_set.identity), self.source_file, self.owner_path)
            spec.register(size_set)


def load_size_declaration(
    spec: Spec,
    directory: str,
    owner_path: Path,
    *,
    size_model: type[Size] = Size,
) -> SizeDeclaration | None:
    """Load `<directory>/size.yaml` (if present) and register its `Size` and `SizeSet` members."""
    model_cls = SizeDeclaration if size_model is Size else SizeDeclaration.with_size_model(size_model)
    kind = Kind(model=model_cls, file="size.yaml", required=False, path_segment="")
    loaded = load_file(spec, kind, directory, owner_path)
    if loaded is None:
        return None
    loaded.register_members(spec)
    return loaded
