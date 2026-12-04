// Exceptions of the EXCEPTION class. An extension adds its exceptions as clauses.
scattered enum exception_kind
enum clause exception_kind = SINGLE_STEP
enum clause exception_kind = EXPLICIT_BREAKPOINT
enum clause exception_kind = PRIVILEGE_VIOLATION
enum clause exception_kind = SYSTEM_CALL
enum clause exception_kind = DIVIDE_BY_ZERO
enum clause exception_kind = SIGNED_DIVIDE_OVERFLOW
enum clause exception_kind = EXECUTION_BREAKPOINT
enum clause exception_kind = MEMORY_READ_WATCHPOINT
enum clause exception_kind = MEMORY_WRITE_WATCHPOINT
enum clause exception_kind = ATOMIC_MEMORY_WATCHPOINT
enum clause exception_kind = INVALID_OPCODE
enum clause exception_kind = INVALID_ADDRESSING_FORM
enum clause exception_kind = RESERVED_INSTRUCTION_ENCODING
enum clause exception_kind = UNAVAILABLE_INSTRUCTION_EXTENSION
enum clause exception_kind = EXPLICIT_ILLEGAL_INSTRUCTION
enum clause exception_kind = TRUNCATED_INSTRUCTION
enum clause exception_kind = INVALID_OPERAND_RELATION
enum clause exception_kind = PAGE_NOT_PRESENT
enum clause exception_kind = PAGE_PERMISSION_VIOLATION
enum clause exception_kind = MALFORMED_PAGE_TABLE_ENTRY
enum clause exception_kind = NONCANONICAL_ADDRESS
enum clause exception_kind = SEGMENT_BOUNDS_VIOLATION
enum clause exception_kind = ALIGNMENT_FAULT
enum clause exception_kind = MEMORY_TYPE_FAULT
enum clause exception_kind = PHYSICAL_ADDRESS_FAULT
enum clause exception_kind = MMIO_ALIGNMENT_FAULT
enum clause exception_kind = UNSUPPORTED_MMIO_OPERATION
enum clause exception_kind = INVALID_CONTROL_SELECTOR
enum clause exception_kind = RESERVED_CONTROL_BITS
enum clause exception_kind = INVALID_CONTROL_VALUE
enum clause exception_kind = INVALID_CONTROL_TRANSITION
enum clause exception_kind = BUS_NO_RESPONDER
enum clause exception_kind = BUS_ACCESS_DENIED
enum clause exception_kind = BUS_TIMEOUT
enum clause exception_kind = BUS_DATA_ERROR
enum clause exception_kind = BUS_OTHER_ERROR
enum clause exception_kind = EVENT_ENTRY_STATE_FAILURE
enum clause exception_kind = EVENT_STACK_STATE_FAILURE
enum clause exception_kind = EVENT_FRAME_ADDRESS_FAILURE
enum clause exception_kind = EVENT_FRAME_STORE_FAILURE
enum clause exception_kind = MACHINE_CHECK

enum frame_type = {BASIC, ERROR, PAGE, AUXILIARY}

// The saved PC of an exception, as the Saved PC column of the event-code table gives it.
enum saved_pc = {Saved_instruction, Saved_following, Saved_failed_delivery, Saved_error_code}

struct exception_attributes = {
  selector : bits(24),
  frame : frame_type,
  saved : saved_pc,
}

val exception_attributes : exception_kind -> exception_attributes
scattered function exception_attributes

function clause exception_attributes(SINGLE_STEP) = struct {selector = 0x000000, frame = BASIC, saved = Saved_following}
function clause exception_attributes(EXPLICIT_BREAKPOINT) = struct {selector = 0x000001, frame = BASIC, saved = Saved_following}
function clause exception_attributes(PRIVILEGE_VIOLATION) = struct {selector = 0x000002, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(SYSTEM_CALL) = struct {selector = 0x000003, frame = BASIC, saved = Saved_following}
function clause exception_attributes(DIVIDE_BY_ZERO) = struct {selector = 0x000004, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(SIGNED_DIVIDE_OVERFLOW) = struct {selector = 0x000005, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(EXECUTION_BREAKPOINT) = struct {selector = 0x000006, frame = ERROR, saved = Saved_instruction}
function clause exception_attributes(MEMORY_READ_WATCHPOINT) = struct {selector = 0x000007, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(MEMORY_WRITE_WATCHPOINT) = struct {selector = 0x000008, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(ATOMIC_MEMORY_WATCHPOINT) = struct {selector = 0x000009, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(INVALID_OPCODE) = struct {selector = 0x000010, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(INVALID_ADDRESSING_FORM) = struct {selector = 0x000011, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(RESERVED_INSTRUCTION_ENCODING) = struct {selector = 0x000012, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(UNAVAILABLE_INSTRUCTION_EXTENSION) = struct {selector = 0x000013, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(EXPLICIT_ILLEGAL_INSTRUCTION) = struct {selector = 0x000014, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(TRUNCATED_INSTRUCTION) = struct {selector = 0x000015, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(INVALID_OPERAND_RELATION) = struct {selector = 0x000016, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(PAGE_NOT_PRESENT) = struct {selector = 0x000020, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(PAGE_PERMISSION_VIOLATION) = struct {selector = 0x000021, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(MALFORMED_PAGE_TABLE_ENTRY) = struct {selector = 0x000022, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(NONCANONICAL_ADDRESS) = struct {selector = 0x000023, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(SEGMENT_BOUNDS_VIOLATION) = struct {selector = 0x000024, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(ALIGNMENT_FAULT) = struct {selector = 0x000025, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(MEMORY_TYPE_FAULT) = struct {selector = 0x000026, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(PHYSICAL_ADDRESS_FAULT) = struct {selector = 0x000030, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(MMIO_ALIGNMENT_FAULT) = struct {selector = 0x000031, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(UNSUPPORTED_MMIO_OPERATION) = struct {selector = 0x000032, frame = PAGE, saved = Saved_instruction}
function clause exception_attributes(INVALID_CONTROL_SELECTOR) = struct {selector = 0x000040, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(RESERVED_CONTROL_BITS) = struct {selector = 0x000041, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(INVALID_CONTROL_VALUE) = struct {selector = 0x000042, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(INVALID_CONTROL_TRANSITION) = struct {selector = 0x000043, frame = BASIC, saved = Saved_instruction}
function clause exception_attributes(BUS_NO_RESPONDER) = struct {selector = 0x000070, frame = AUXILIARY, saved = Saved_instruction}
function clause exception_attributes(BUS_ACCESS_DENIED) = struct {selector = 0x000071, frame = AUXILIARY, saved = Saved_instruction}
function clause exception_attributes(BUS_TIMEOUT) = struct {selector = 0x000072, frame = AUXILIARY, saved = Saved_instruction}
function clause exception_attributes(BUS_DATA_ERROR) = struct {selector = 0x000073, frame = AUXILIARY, saved = Saved_instruction}
function clause exception_attributes(BUS_OTHER_ERROR) = struct {selector = 0x000074, frame = AUXILIARY, saved = Saved_instruction}
function clause exception_attributes(EVENT_ENTRY_STATE_FAILURE) = struct {selector = 0x000078, frame = AUXILIARY, saved = Saved_failed_delivery}
function clause exception_attributes(EVENT_STACK_STATE_FAILURE) = struct {selector = 0x000079, frame = AUXILIARY, saved = Saved_failed_delivery}
function clause exception_attributes(EVENT_FRAME_ADDRESS_FAILURE) = struct {selector = 0x00007A, frame = AUXILIARY, saved = Saved_failed_delivery}
function clause exception_attributes(EVENT_FRAME_STORE_FAILURE) = struct {selector = 0x00007B, frame = AUXILIARY, saved = Saved_failed_delivery}
function clause exception_attributes(MACHINE_CHECK) = struct {selector = 0x00007C, frame = AUXILIARY, saved = Saved_error_code}

// The payload slots of the frame of an event. A slot that the event does not produce is None.
struct event_payload = {
  error_code : bits(64),
  fault_ea : option(bits(64)),
  fault_linear : option(bits(64)),
  aux : option(bits(64)),
}

let no_payload : event_payload = struct {error_code = sail_zeros(64), fault_ea = None(), fault_linear = None(), aux = None()}

struct raised_event = {
  kind : exception_kind,
  payload : event_payload,
}

// An architectural event ends the instruction. A model error is a defect of the model.
union exception = {
  Event : raised_event,
  Model_error : string,
}

val model_error : forall ('a : Type). string -> 'a
function model_error(message) = throw(Model_error(message))

val raise_with : forall ('a : Type). (exception_kind, event_payload) -> 'a
function raise_with(kind, payload) = throw(Event(struct {kind, payload}))

val raise : forall ('a : Type). exception_kind -> 'a
function raise(kind) = raise_with(kind, no_payload)

// The ERROR_CODE layouts that several events share.
bitfield page_error_code : bits(64) = {
  ACCESS_SIZE : 29 .. 27,
  FAULT_LINEAR_VALID : 25,
  FAULT_EA_VALID : 24,
  OPERAND : 23 .. 16,
  WALK_LEVEL : 14 .. 12,
  ATOMIC : 11,
  USER_DOMAIN : 10,
  ACCESS : 9 .. 8,
}

// The values of the ACCESS field of PAGE_ERROR_CODE.
enum page_access = {Access_none, Access_read, Access_write, Access_execute}

mapping page_access_bits : page_access <-> bits(2) = {
  Access_none <-> 0b00,
  Access_read <-> 0b01,
  Access_write <-> 0b10,
  Access_execute <-> 0b11,
}
