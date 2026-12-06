"""`register.yaml` in the FP module: a single register, which may hold the FP flags, or numbered registers."""

from bedrock.fp.declaration.register.single import SingleRegisterDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration

type RegisterDeclaration = GenericRegisterDeclaration[SingleRegisterDeclaration]
