"""A reset value that differs between a cold and a warm reset."""

from typing import Literal

from bedrock.declaration.main import Declaration


class RegisterResetDeclaration[ColdT](Declaration):
    """A cold reset sets the value `cold` names; a warm reset keeps the value."""

    cold: ColdT
    warm: Literal["preserve"]
