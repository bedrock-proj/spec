"""`call_relocation.yaml`: the call instruction and the relocation each form of a call uses."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class CallRelocationFormsDeclaration(Declaration):
    """The relocation of a direct call, a call through the PLT, and the short forms of each."""

    direct: SpecificationReferenceDeclaration
    direct_short: SpecificationReferenceDeclaration
    plt: SpecificationReferenceDeclaration
    plt_short: SpecificationReferenceDeclaration
    plt_address: SpecificationReferenceDeclaration


class CallRelocationDeclaration(Declaration):
    """The instruction a call uses and its relocations."""

    instruction: SpecificationReferenceDeclaration
    forms: CallRelocationFormsDeclaration
