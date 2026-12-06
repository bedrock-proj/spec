"""A path into the declaration tree, written in YAML as a string with the `!ref` tag."""

import re
from typing import Literal

from pydantic import model_validator

from bedrock.declaration.main import Declaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference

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
        if isinstance(value, str):
            raise ValueError(f"a reference is written `!ref <path>`, not as plain text: {value!r}")
        if not isinstance(value, TaggedSpecificationReference):
            return value
        match = _PATTERN.fullmatch(value.text)
        if match is None:
            raise ValueError(f"not a reference: {value.text!r}")
        members = match["members"]
        return {
            "spec": match["spec"],
            "path": tuple(match["path"].split("/")[1:]),
            "members": tuple(members.split(".")) if members else (),
        }
