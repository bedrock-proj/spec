"""A slot of a table the run-time system lays out: the GOT, the TCB, a TLS descriptor."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class TableSlotDeclaration(Declaration):
    """A slot of the table, in table order."""

    name: str
    description: LatexString
