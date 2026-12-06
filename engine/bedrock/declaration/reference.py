"""A path into the declaration tree, written as a string in YAML."""

import re
from typing import Literal

from pydantic import model_validator

from bedrock.declaration.main import Declaration

_PATTERN = re.compile(
    r"(?P<spec>isa|elf|c/abi)(?P<path>(?:/[A-Za-z0-9_]+)*)(?:#(?P<members>[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*))?"
)


class SpecificationReferenceDeclaration(Declaration):
    """`<spec>/<path>#<member>.<member>`. The path names a directory or a `<path>.yaml` file; members are optional.

    Parsing does not look the target up.
    """

    spec: Literal["isa", "elf", "c/abi"]
    path: tuple[str, ...]
    members: tuple[str, ...]

    @model_validator(mode="before")
    @classmethod
    def _parse(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        match = _PATTERN.fullmatch(value)
        if match is None:
            raise ValueError(f"not a reference: {value!r}")
        members = match["members"]
        return {
            "spec": match["spec"],
            "path": tuple(match["path"].split("/")[1:]),
            "members": tuple(members.split(".")) if members else (),
        }
