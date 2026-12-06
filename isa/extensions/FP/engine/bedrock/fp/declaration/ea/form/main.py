"""`form.yaml` under FP's `ea/<profile>/`: the base forms and the floating-point immediate form."""

from typing import Annotated

from pydantic import Field

from bedrock.fp.declaration.ea.form.float_immediate import EaFloatImmediateFormDeclaration
from bedrock.isa.declaration.ea.form.escape import EaEscapeFormDeclaration
from bedrock.isa.declaration.ea.form.immediate import EaImmediateFormDeclaration
from bedrock.isa.declaration.ea.form.memory import EaMemoryFormDeclaration

type EaFormDeclaration = Annotated[
    EaMemoryFormDeclaration | EaEscapeFormDeclaration | EaImmediateFormDeclaration | EaFloatImmediateFormDeclaration,
    Field(discriminator="kind"),
]
