"""Engine code of the FP extension: what it adds to the families and the declarations of the units that depend on it."""

from typing import Annotated

from pydantic import AfterValidator, ValidationInfo

from bedrock.bits import BYTE
from bedrock.fp.condition import FLOAT_CONDITION
from bedrock.fp.constant import FloatConstantTable
from bedrock.fp.ea.float_immediate import FloatImmediateForm
from bedrock.fp.fflags import FFLAGS, FFlags
from bedrock.fp.float_format import FloatFormat
from bedrock.instruction import Instruction
from bedrock.schema_extension import SchemaExtension
from bedrock.size import Size


def _as_wide_as_size(chosen: FloatFormat, info: ValidationInfo) -> FloatFormat:
    """A size is as wide as its format."""
    size_bytes = info.data.get("bytes")
    if size_bytes is not None and size_bytes * BYTE != chosen.bits:
        raise ValueError(f"the size is {size_bytes * BYTE} bits, but {chosen} is {chosen.bits}")
    return chosen


CONTRIBUTIONS = (
    FLOAT_CONDITION,
    FloatImmediateForm,
    FloatConstantTable,
    SchemaExtension(Size, {"format": Annotated[FloatFormat, AfterValidator(_as_wide_as_size)]}),
    FFLAGS,
    SchemaExtension(Instruction, {"fflags": FFlags}),
)
