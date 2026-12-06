from bedrock.declaration.main import load
from bedrock.fp.declaration.register.extension_group_directory import RegisterExtensionGroupDirectoryDeclaration
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from tests.specification import ISA

REGISTERS = ISA / "extensions/FP/registers"


def test_a_group_the_extension_adds_reads_as_the_group() -> None:
    group = load(RegisterExtensionGroupDirectoryDeclaration, REGISTERS / "FLOAT").group
    assert type(group) is RegisterGroupDeclaration
    assert group.width == 64


def test_a_base_group_reads_as_what_it_augments() -> None:
    group = load(RegisterExtensionGroupDirectoryDeclaration, REGISTERS / "STATE").group
    assert type(group) is RegisterGroupAugmentsDeclaration
    assert group.augments.path == ("registers", "STATE")
    assert len(group.references) == 1
