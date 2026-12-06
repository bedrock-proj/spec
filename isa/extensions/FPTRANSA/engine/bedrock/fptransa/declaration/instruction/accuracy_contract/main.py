"""`accuracy_contract`: how close an approximate transcendental instruction comes to its reference function."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.anchor import (
    InstructionAccuracyContractAnchorDeclaration,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.notation import (
    InstructionAccuracyContractNotationString,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.property import (
    InstructionAccuracyContractPropertyDeclaration,
)


class InstructionAccuracyContractDeclaration(Declaration):
    """The contract `contract_id`: the `reference` function, written as `notation` (one for each result), over
    `domain`; its special values, its anchors, its properties and its notes."""

    contract_id: int
    reference: LatexString
    domain: LatexString
    notation: InstructionAccuracyContractNotationString | Sequence[InstructionAccuracyContractNotationString]
    anchors: Sequence[InstructionAccuracyContractAnchorDeclaration]
    properties: Sequence[InstructionAccuracyContractPropertyDeclaration]
    special_values: Sequence[LatexString]
    notes: Sequence[LatexString] = ()
