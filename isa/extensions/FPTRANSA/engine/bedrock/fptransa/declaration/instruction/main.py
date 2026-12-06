"""`instruction.yaml` of FPTRANSA: the FP keys and the accuracy contract."""

from bedrock.fp.declaration.instruction.main import InstructionDeclaration as FpInstructionDeclaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.main import AccuracyContractDeclaration


class InstructionDeclaration(FpInstructionDeclaration):
    """An approximate transcendental instruction."""

    accuracy_contract: AccuracyContractDeclaration
