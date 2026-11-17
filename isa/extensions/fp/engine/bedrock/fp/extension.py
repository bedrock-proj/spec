"""Engine code of the FP extension: what it adds to the families of the units that depend on it."""

from bedrock.fp.constant import FloatConstantTable
from bedrock.fp.ea.float_immediate import FloatImmediateForm

CONTRIBUTIONS = (FloatImmediateForm, FloatConstantTable)
