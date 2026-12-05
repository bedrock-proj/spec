from __future__ import annotations

from bedrock.cpuid.header import selector


def test_a_selector_holds_the_class_leaf_and_index_in_their_fields() -> None:
    # CPUID selector: class in bits 63..32, leaf in bits 31..16, index in bits 15..0.
    assert selector(0x1234, 0x56, 0x78) == 0x0000_1234_0056_0078
    assert selector(1, 0) == 1 << 32
