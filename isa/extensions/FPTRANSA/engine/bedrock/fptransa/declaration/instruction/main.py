"""An instruction of FPTRANSA: an FP instruction with its accuracy contract."""

from bedrock.fp.declaration.instruction.main import InstructionDeclaration as FpInstructionDeclaration
from bedrock.fptransa.declaration.instruction.accuracy_contract.main import InstructionAccuracyContractDeclaration


class InstructionDeclaration(FpInstructionDeclaration):
    """An instruction of FPTRANSA."""

    accuracy_contract: InstructionAccuracyContractDeclaration
