from __future__ import annotations

from bedrock.declaration.path import Path
from bedrock.instruction import Instruction
from bedrock.specification import Isa


def test_a_form_requires_the_availability_of_its_unit_and_of_the_units_it_depends_on(isa_spec: Isa) -> None:
    # U-101: the loader adds the availability bits of the instruction's extension and of the extensions it depends on.
    # VECTORFP depends on VECTOR and FP.
    instruction = isa_spec.require(Path.parse("isa/extensions/VECTORFP/instructions/VFDUP"), Instruction)
    required = {
        field.identity
        for form in instruction.forms
        for field in form.all_required_cpuid(isa_spec.unit_of(instruction), instruction.required_cpuid)
    }
    assert {"VECTORFP", "VECTOR", "FP"} <= required
