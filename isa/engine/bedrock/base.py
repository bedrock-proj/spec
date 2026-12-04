"""Engine code of the base: the kinds every unit may have, in load order, and the base's form and operand types."""

from bedrock.control_register.kind import CONTROL_REGISTERS
from bedrock.cpuid.kind import CPUID_CLASSES, CPUID_INDICES
from bedrock.debug.kind import TRIGGER_SLOT
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.compact.immediate import ImmediateForm
from bedrock.ea.form.compact.memory import MemoryForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.kind import EA
from bedrock.ea.update import UpdateAmount
from bedrock.event.kind import ERROR_CODES, EVENT_CLASSES, EVENT_FRAME, FRAME_TYPES
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.group.register import RegisterOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.implicit_register import ImplicitRegisterOperand
from bedrock.instruction.operand.memory import MemoryOperand
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.stack import StackOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.opcode_space.kind import OPCODE_SPACE
from bedrock.operand_table.kind import CONDITION_CODE, MEMORY_ORDER
from bedrock.page_table.kind import PAGE_TABLE
from bedrock.register.kind import REGISTER_FORMATS, REGISTERS
from bedrock.register.role import DATA_SEGMENT, FLAGS, PROGRAM_COUNTER
from bedrock.size.kind import SIZE
from bedrock.stack_record.kind import STACK_RECORDS
from bedrock.state_record.kind import STATE_RECORDS
from bedrock.term.kind import TERMS

CONTRIBUTIONS = (
    OPCODE_SPACE,
    SIZE,
    CONDITION_CODE,
    MEMORY_ORDER,
    REGISTER_FORMATS,
    REGISTERS,
    CONTROL_REGISTERS,
    CPUID_CLASSES,
    CPUID_INDICES,
    PAGE_TABLE,
    TRIGGER_SLOT,
    STATE_RECORDS,
    STACK_RECORDS,
    EVENT_FRAME,
    FRAME_TYPES,
    ERROR_CODES,
    EVENT_CLASSES,
    EA,
    UpdateAmount("scale", "scale", "the interpretation width in bytes"),
    UpdateAmount("one", "1", "1, before scaling"),
    FLAGS,
    PROGRAM_COUNTER,
    DATA_SEGMENT,
    INSTRUCTIONS,
    TERMS,
    MemoryForm,
    ImmediateForm,
    EscapeForm,
    ExtendedForm,
    RegisterOperand,
    RegisterPairOperand,
    ImmediateOperand,
    RelativeTargetOperand,
    SizeOperand,
    TableOperand,
    CpuidIndexOperand,
    EaOperand,
    ControlRegisterOperand,
    FixedImmediateOperand,
    FixedRegisterOperand,
    FixedSizeOperand,
    NextInstructionOperand,
    ImplicitRegisterOperand,
    StackOperand,
    MemoryOperand,
)
