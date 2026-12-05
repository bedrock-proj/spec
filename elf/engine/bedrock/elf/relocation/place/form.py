"""The payload of an EA form: a relocation place (U-149)."""

from __future__ import annotations

from collections.abc import Iterator

from bedrock.declaration.reference import Ref
from bedrock.ea.form import Form
from bedrock.ea.form.compact import CompactForm
from bedrock.elf.relocation.place import FieldSite, Place, Width
from bedrock.specification import Isa


class FormPlace(Place):
    """The payload of an EA form: a displacement, an absolute address or an immediate."""

    form: Ref[Form]

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        form = self.form.target
        address = form.memory_address()
        relative = address is not None and address.relative()
        if isinstance(form, CompactForm):
            for encoding in form.encodings(isa.address_bits):
                if encoding.payload is not None:
                    yield FieldSite(form.path, encoding.payload.bits, relative)

    def describe(self) -> str:
        return f"the {self.form.path} payload"
