"""Members of a node of the declaration tree, named by a range or a list of names."""

from collections.abc import Mapping
from typing import cast

from pydantic import model_validator

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration


class SpecificationMemberSetDeclaration(Declaration):
    """`{collection, range: {start, end}}` or `{collection, list: [name]}`: members of the node `collection` names.

    Either way the names become one set of names (`members`): a range goes to its ranges, a list to its values.
    """

    collection: SpecificationReferenceDeclaration
    members: ScalarSetDeclaration[str]

    @model_validator(mode="before")
    @classmethod
    def _members(cls, data: object) -> object:
        if not isinstance(data, Mapping):
            return data
        fields = dict(cast(Mapping[str, object], data))
        # Keyword construction hands over `members` itself.
        if "members" in fields:
            return fields
        if ("range" in fields) == ("list" in fields):
            raise ValueError("write exactly one of `range` and `list`")
        if "range" in fields:
            if not isinstance(fields["range"], Mapping):
                raise ValueError("`range` is `{start, end}`")
            fields["members"] = fields.pop("range")
        else:
            if not isinstance(fields["list"], list):
                raise ValueError("`list` is a list of names")
            fields["members"] = fields.pop("list")
        return fields
