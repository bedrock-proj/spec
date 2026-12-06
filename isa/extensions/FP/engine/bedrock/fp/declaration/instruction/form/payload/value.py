"""A floating-point constant a payload selects."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class InstructionFormPayloadValueDeclaration(Declaration):
    """The constant `name` that the payload value `value` selects, with its bits at size `S` (`s`) and at size `D`
    (`d`)."""

    name: str
    value: int
    s: int
    d: int
    description: LatexString
