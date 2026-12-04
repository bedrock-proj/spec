// Values that the specification leaves to the implementation. The model takes them from its configuration.

let pabits : range(32, 56) = config implementation.pabits
let translation_format_la45 : bool = config implementation.translation_formats.la45
let translation_format_la56 : bool = config implementation.translation_formats.la56
let interrupt_max_id : range(1, 16777215) = config implementation.interrupt_max_id

// Availability bits of the EXTENSION_DIRECTORY FEATURES index.
let available_fp : bool = config implementation.extensions.fp
let available_fptransa : bool = config implementation.extensions.fptransa
let available_vector : bool = config implementation.extensions.vector
let available_vectorfp : bool = config implementation.extensions.vectorfp
let available_wait : bool = config implementation.extensions.wait
let available_cfi : bool = config implementation.extensions.cfi

// A physical address range that the platform gives the device class.
struct device_range = {
  base : bits(64),
  size : bits(64),
}

let device_ranges : list(device_range) = config platform.device_ranges

// The CPUID results must describe one implementation that the specification allows.
val implementation_is_valid : unit -> bool
function implementation_is_valid() =
  (translation_format_la45 | translation_format_la56)
  & (not_bool(available_fptransa) | available_fp)
  & (not_bool(available_vectorfp) | (available_vector & available_fp))
