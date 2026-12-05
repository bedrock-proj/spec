"""FpExtension: FP, which also declares the floating-point compare conditions."""

from bedrock.fp.value_table.condition import FloatConditions
from bedrock.specification import Extension


class FpExtension(Extension):
    contents = (FloatConditions,)


EXTENSION = FpExtension
