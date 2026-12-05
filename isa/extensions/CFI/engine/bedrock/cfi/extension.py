"""CfiExtension: CFI, which also declares the instructions that pass the landing check."""

from bedrock.cfi.landing import LandingInstructions
from bedrock.specification import Extension


class CfiExtension(Extension):
    contents = (LandingInstructions,)


EXTENSION = CfiExtension
