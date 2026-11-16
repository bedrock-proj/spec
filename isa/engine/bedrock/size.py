"""Size names and size-set tables (isa/size.yaml and each extension's size.yaml)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.space import KeySpace
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.unit import Unit


class Size(Entity):
    bytes: int = Field(gt=0)


class SizeCode(Entity):
    """One row of a size set: the selector value that picks a size. Its name is the size's name."""

    size: Ref[Size] | LocalName[Size]
    value: int = Field(ge=0)

    _size: Size | None = PrivateAttr(default=None)

    @property
    def target(self) -> Size:
        if self._size is None:
            raise RuntimeError(f"{self.path}: size is not resolved")
        return self._size

    @model_validator(mode="before")
    @classmethod
    def _name(cls, data: Any) -> Any:
        if isinstance(data, dict) and "name" not in data and isinstance(data.get("size"), str):
            return {"name": data["size"].rsplit("#", 1)[-1], **data}
        return data


class SizeSet(Entity):
    """The values a size selector field encodes."""

    codes: Collection[Keys[Name, Number], SizeCode]

    @property
    def width(self) -> int:
        """Bits needed for the largest value."""
        return max(max(code.value for code in self.codes).bit_length(), 1)

    @property
    def values(self) -> dict[str, int]:
        return {code.name: code.value for code in self.codes}


class SizeTable(BaseModel):
    """A unit's size.yaml. A size and a size set are named by their key; a size set's value is its list of codes."""

    model_config = ConfigDict(extra="forbid")

    sizes: Collection[Name, Size] = Collection((), ())
    sets: Collection[Name, SizeSet] = Collection((), ())

    @model_validator(mode="before")
    @classmethod
    def _names(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        named = dict(data)
        if isinstance(data.get("sizes"), dict):
            named["sizes"] = {key: _named(key, body) for key, body in data["sizes"].items()}
        if isinstance(data.get("sets"), dict):
            named["sets"] = {
                key: _named(key, {"codes": body} if isinstance(body, list) else body)
                for key, body in data["sets"].items()
            }
        return named


def _named(name: str, body: Any) -> Any:
    return {"name": name, **body} if isinstance(body, dict) else body


class SizeKind(Kind[Unit]):
    slot = "size"

    def load(self, context: LoadContext, unit: Unit) -> SizeTable | None:
        relative = f"{unit.root}/size.yaml"
        if not context.exists(relative):
            return None
        table = context.validate(SizeTable, context.read(relative), relative)
        path = f"{unit.path}/size"
        for size in table.sizes:
            context.registry.add(size, f"{path}#{size.name}")
        for size_set in table.sets:
            context.registry.add(size_set, f"{path}#{size_set.name}")
            for code in size_set.codes:
                context.registry.add(code, f"{path}#{size_set.name}.{code.name}")
        return table

    def check(self, context: LoadContext, unit: Unit, table: SizeTable) -> None:
        for size in table.sizes:
            context.spaces["Size"].add(Name(size.name), size.path)
        for size_set in table.sets:
            context.spaces["SizeSet"].add(Name(size_set.name), size_set.path)
            if not len(size_set.codes):
                raise LoadError(f"{size_set.path}: a size set needs at least one code")
            names: KeySpace[Name] = KeySpace(f"{size_set.path} names")
            values: KeySpace[Number] = KeySpace(f"{size_set.path} values")
            for code in size_set.codes:
                if isinstance(code.size, LocalName):
                    local = table.sizes.label(code.size.name)
                    if local is None:
                        raise LoadError(f"{code.path}: no size {code.size.name} in {table.path}")
                    code.size.bind(local)
                    code._size = local
                else:
                    code._size = code.size.get()
                names.add(Name(code.name), code.path)
                values.add(Number(code.value, code.value), code.path)


KIND = SizeKind()
