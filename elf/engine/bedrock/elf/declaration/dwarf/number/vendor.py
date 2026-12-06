"""DWARF numbers left to a vendor."""

from bedrock.declaration.main import Declaration


class DwarfVendorNumberDeclaration(Declaration):
    """`vendor_numbers` numbers from `number` up that a vendor may use."""

    number: int
    vendor_numbers: int
