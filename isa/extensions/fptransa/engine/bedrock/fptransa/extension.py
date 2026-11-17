"""Engine code of the FPTRANSA extension: what it adds to the declarations of the units that depend on it."""

from bedrock.fptransa.accuracy import AccuracyContract
from bedrock.instruction import Instruction
from bedrock.schema_extension import SchemaExtension

CONTRIBUTIONS = (SchemaExtension(Instruction, {"accuracy_contract": AccuracyContract}),)
