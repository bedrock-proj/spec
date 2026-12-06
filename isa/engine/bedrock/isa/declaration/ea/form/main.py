"""`form.yaml` under `ea/<profile>/`: one form of an EA profile."""

from typing import Annotated

from pydantic import Field

from bedrock.isa.declaration.ea.form.escape import EaEscapeFormDeclaration
from bedrock.isa.declaration.ea.form.immediate import EaImmediateFormDeclaration
from bedrock.isa.declaration.ea.form.memory import EaMemoryFormDeclaration

type EaFormDeclaration = Annotated[
    EaMemoryFormDeclaration | EaEscapeFormDeclaration | EaImmediateFormDeclaration, Field(discriminator="kind")
]
