"""`group.yaml`: a register group and the width of its registers."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RegisterGroupNotationDeclaration(Declaration):
    """How the text writes one register of the group, and a pair of them (`Rn`, `PAIRn`)."""

    single: str
    pair: str | None = None


class RegisterGroupDeclaration(Declaration):
    """A register group. Its width is a number of bits or a reference to a size."""

    title: LatexString
    description: LatexString
    width: int | SpecificationReferenceDeclaration
    notation: RegisterGroupNotationDeclaration | None = None
