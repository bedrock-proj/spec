"""Engine code of the FP extension."""

from bedrock.fp.ea import FloatImmediateForm
from bedrock.fp.fconst import FconstTable

EA_FORM_KINDS = {"float_immediate": FloatImmediateForm}
VALUE_TABLES = {"fconst": FconstTable}
