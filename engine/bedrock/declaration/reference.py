"""A path into the declaration tree, written in YAML as a string with the `!ref` tag."""

import re
from typing import Literal, Self

from pydantic import ValidationInfo, model_validator

from bedrock.declaration.main import Declaration
from bedrock.declaration.reading import DeclarationReading
from bedrock.declaration.tagged_reference import TaggedSpecificationReference

_PATTERN = re.compile(
    r"(?P<spec>isa|elf|c/abi)(?P<path>(?:/[A-Za-z0-9_]+)*)(?:#(?P<members>[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*))?"
)


class SpecificationReferenceDeclaration(Declaration):
    """`<spec>/<path>#<member>.<member>`. The path names a directory or a `<path>.yaml` file; members are optional.

    Parsing does not look the target up. In a file that a reading validates, the reference adds itself to the file's
    list of references.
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

    @property
    def text(self) -> str:
        """The reference as YAML writes it after `!ref`."""
        path = "".join(f"/{part}" for part in self.path)
        members = f"#{'.'.join(self.members)}" if self.members else ""
        return f"{self.spec}{path}{members}"

    @model_validator(mode="after")
    def _hold(self, info: ValidationInfo) -> Self:
        # The file's declaration takes the list when its file is validated.
        references = DeclarationReading.references(info)
        if references is not None:
            references.append(self)
        return self
