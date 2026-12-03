"""The compiler runtime helpers (U-147, U-150): each helper's kind, its operation, its C signature and the C operator
and types it stands in for.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from bedrock.c_abi.data_model import DataModel
from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind

DATA_MODEL = "c/abi/DATA_MODEL"

# The short type names that signatures use, each with the C type it stands for.
ABBREVIATIONS: dict[str, str] = {
    "i128": "__int128",
    "u128": "unsigned __int128",
    "c32": "float _Complex",
    "c64": "double _Complex",
    "u32": "unsigned int",
    "u64": "unsigned long",
}

_SIGNATURE = re.compile(r"(?P<result>\w+)\((?P<parameters>\w+(?:, \w+)*)\)")


@dataclass(frozen=True)
class CSignature:
    result: str
    parameters: tuple[str, ...]

    def __str__(self) -> str:
        return f"{self.result}({', '.join(self.parameters)})"

    def types(self) -> tuple[str, ...]:
        return (self.result, *self.parameters)


def _signature(text: Any) -> CSignature:
    if not isinstance(text, str) or (found := _SIGNATURE.fullmatch(text)) is None:
        raise ValueError(f"{text!r} is not a signature result(parameter, ...)")
    return CSignature(found["result"], tuple(found["parameters"].split(", ")))


class HelperKind(StrEnum):
    INT128 = "int128"
    CONVERSION = "conversion"
    COMPLEX = "complex"
    BINARY128 = "binary128"


class Operator(StrEnum):
    """The C operators that a helper stands in for."""

    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"
    REMAINDER = "remainder"
    SHIFT_LEFT = "shift_left"
    SHIFT_RIGHT_ARITHMETIC = "shift_right_arithmetic"
    SHIFT_RIGHT_LOGICAL = "shift_right_logical"
    CONVERT = "convert"
    EQUAL = "equal"
    NOT_EQUAL = "not_equal"
    LESS = "less"
    LESS_EQUAL = "less_equal"
    GREATER = "greater"
    GREATER_EQUAL = "greater_equal"
    UNORDERED = "unordered"


class Replaces(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operator: Operator
    types: list[str] = Field(min_length=1)


class Helper(Entity):
    """The helper's name is its symbol."""

    kind: HelperKind
    operation: str = Field(min_length=1)
    signature: Annotated[CSignature, BeforeValidator(_signature)]
    replaces: Replaces


class HelperCollectionKind(CollectionKind[Any, Helper]):
    def check(self, context: LoadContext, owner: Any, helpers: Collection[Any, Helper]) -> None:
        model = context.registry.get(DATA_MODEL)
        if not isinstance(model, DataModel):
            raise LoadError(f"{helpers.path}: the helpers need the data model {DATA_MODEL}")
        known = set(model.types) | set(ABBREVIATIONS)
        replaced: dict[tuple[str, tuple[str, ...]], str] = {}
        for helper in helpers:
            for name in (*helper.signature.types(), *helper.replaces.types):
                if name not in known:
                    raise LoadError(f"{helper.path}: {name!r} is not a type of the data model")
            key = (helper.replaces.operator.value, tuple(helper.replaces.types))
            if key in replaced:
                raise LoadError(f"{helper.path} and {replaced[key]} both stand in for {key[0]} of {list(key[1])}")
            replaced[key] = helper.path


HELPERS = HelperCollectionKind(
    "helpers", DirectoryLayout("helpers", "helper", "helper"), Collection[Name[CollectionScope], Helper]
)
