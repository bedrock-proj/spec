"""`accuracy_contract`: how close an approximate transcendental instruction comes to its reference function."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.anchor import AccuracyContractAnchorDeclaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.notation import AccuracyContractNotationString
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.main import (
    AccuracyContractPropertyDeclaration,
)


class AccuracyContractDeclaration(Declaration):
    """The contract `contract_id`: the `reference` function, written as `notation` (one for each result), over
    `domain`; its special values, its anchors, its properties and its notes."""

    contract_id: int
    reference: LatexString
    notation: AccuracyContractNotationString | Sequence[AccuracyContractNotationString]
    domain: LatexString
    special_values: Sequence[LatexString]
    anchors: Sequence[AccuracyContractAnchorDeclaration]
    properties: Sequence[AccuracyContractPropertyDeclaration]
    notes: Sequence[LatexString] = ()
