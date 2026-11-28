"""Engine code of the FP extension: what it adds to the families and the declarations of the units that depend on it."""

from bedrock.fp.condition import FLOAT_CONDITION
from bedrock.fp.constant import FloatConstantTable
from bedrock.fp.ea.float_immediate import FloatImmediateForm
from bedrock.fp.fflags import FFlags
from bedrock.fp.float_format import FloatFormat
from bedrock.instruction import Instruction
from bedrock.schema_extension import SchemaExtension
from bedrock.size import Size

CONTRIBUTIONS = (
    FLOAT_CONDITION,
    FloatImmediateForm,
    FloatConstantTable,
    SchemaExtension(Size, {"format": FloatFormat}),
    SchemaExtension(Instruction, {"fflags": FFlags}),
)
