"""A term of an EA form's address."""

from typing import Literal

from pydantic import Field

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class EaFormAddressTermDeclaration(Declaration):
    """The register a field of the form selects, by its letter (D12), or the one `register` names; `update` says how
    the access changes it."""

    field: BitLayoutFieldLetter | None = None
    register_: SpecificationReferenceDeclaration | None = Field(default=None, alias="register")
    update: Literal["post_inc", "pre_dec"] | None = None
