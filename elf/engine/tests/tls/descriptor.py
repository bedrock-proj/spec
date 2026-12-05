"""The TLS descriptor and its sequences (elf-abi/thread-local-storage, U-161, U-283)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.specification import ElfAbi
from bedrock.elf.tls.descriptor import TlsDescriptor

FILE = "elf/tlsdesc.yaml"
CALL = 'call: {assembly: "CALL [R0]", relocation: elf/relocations/R_BEDROCK_TLSDESC_CALL}'


def test_words_and_their_offsets(elf: ElfAbi) -> None:
    # elf-abi/thread-local-storage: 16 bytes, function at +0 and argument at +8.
    descriptor = elf.require(Path.parse("elf/TLSDESC"), TlsDescriptor)
    assert [(row.offset, row.slot.name) for row in descriptor.rows()] == [(0, "function"), (8, "argument")]
    assert (descriptor.size(), descriptor.align) == (16, 16)


def test_replacement_takes_the_length_of_the_sequence(elf: ElfAbi) -> None:
    for sequence in elf.require(Path.parse("elf/TLSDESC"), TlsDescriptor).sequences:
        length = len(sequence.descriptor.encoded.data) + len(sequence.call.encoded.data)
        assert sequence.length == length == len(sequence.replacement.encoded.data)
        assert sequence.replacement.assembly == f"LEN {length}, {sequence.relaxed.assembly}"


def test_replacement_longer_than_the_sequence(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="LEN 10, MOV.Q variable@tls_offset64, R0.: no encoding takes it"):
        changed(
            (
                FILE,
                '"MOV.Q variable@tls_offset32s, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET32S}',
                '"MOV.Q variable@tls_offset64, R0", relocation: elf/relocations/R_BEDROCK_TLS_OFFSET64}',
            )
        )


def test_call_without_its_marker(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match=r"CALL \[R0\] of a descriptor sequence has no relocation"):
        changed(
            (
                FILE,
                CALL + '\n    relaxed: {assembly: "MOV.Q variable@tls_offset32s',
                'call: {assembly: "CALL [R0]"}\n    relaxed: {assembly: "MOV.Q variable@tls_offset32s',
            )
        )
