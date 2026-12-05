"""The Sail project of the ISA (Contract 1): the modules of the generated and the hand-written Sail in the order of
the units' dependencies (U-025). A module lists the hand-written files that are there: the files at the known
places of a unit (U-034), and the file beside each declaration of a register group, a control register or an
instruction that the unit declares (U-018, U-071).
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from bedrock.control_register import ControlRegister
from bedrock.declaration.entity import Entity
from bedrock.layout.field import Field
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.sail.declaration.entity import declared_beside
from bedrock.sail.unit import directory
from bedrock.specification import Isa
from bedrock.unit import Unit

# The hand-written files at the known places of the base unit and of an extension, relative to the unit's directory.
_PRELUDE = ("prelude/builtins.sail", "prelude/errors.sail", "prelude/config.sail")
_CORE = (
    "event/event.sail",
    "registers/state.sail",
    "registers/formats/segment/format.sail",
    "condition_code.sail",
    "memory_order.sail",
)
_SYSTEM = ("page_table/page_table.sail", "memory.sail", "debug/trigger.sail", "opcode_space.sail")
_EA = ("ea/ea.sail", "operand.sail")
_CONTROL_REGISTERS = ("control_registers/hooks.sail",)
_INSTRUCTIONS = ("instructions/begin.sail",)
_POSTLUDE = (
    "postlude/control_register_end.sail",
    "postlude/insts_end.sail",
    "postlude/fetch.sail",
    "postlude/step_common.sail",
    "postlude/step.sail",
    "postlude/validate_config.sail",
    "postlude/model.sail",
    "postlude/emulator.sail",
)
_UNIT_TESTS = "unit_tests"
_EXTENSION_TYPES = "types.sail"
_EXTENSION_EA = "ea/ea.sail"


@dataclass(frozen=True)
class ProjectModule:
    name: str
    requires: tuple[str, ...]
    files: tuple[str, ...]


@dataclass(frozen=True)
class Project:
    modules: tuple[ProjectModule, ...]


class _Files:
    """The hand-written files of the ISA at `root`, as paths from the output directory `output`."""

    def __init__(self, isa: Isa, output: Path) -> None:
        self.isa = isa
        self.output = output

    def _relative(self, found: str) -> str:
        return Path(os.path.relpath(self.isa.root / found, self.output)).as_posix()

    def known(self, unit: Unit, places: Iterable[str]) -> tuple[str, ...]:
        """Each of `places` of `unit` that is there."""
        return tuple(
            self._relative(f"{unit.root_dir}/{place}")
            for place in places
            if (self.isa.root / unit.root_dir / place).is_file()
        )

    def beside(self, unit: Unit, declared: Iterable[Entity]) -> tuple[str, ...]:
        """The file beside each of `declared` that `unit` declares, each once, when it is there."""
        found = (declared_beside(self.isa, entity) for entity in declared if self.isa.unit_of(entity) is unit)
        return tuple(self._relative(path) for path in dict.fromkeys(path for path in found if path is not None))

    def unit_tests(self, unit: Unit) -> tuple[str, ...]:
        """The Sail files under the unit tests of `unit`, which no declaration names."""
        tests = self.isa.root / unit.root_dir / _UNIT_TESTS
        return tuple(
            self._relative(path.relative_to(self.isa.root).as_posix()) for path in sorted(tests.rglob("*.sail"))
        )


def _groups(isa: Isa) -> tuple[Entity, ...]:
    return tuple(entity for entity in isa.entities.values() if isinstance(entity, (RegisterGroup, Register)))


def _control_registers(isa: Isa) -> tuple[Entity, ...]:
    """The control registers, and the fields that a unit adds to another unit's control register."""
    return tuple(
        entity
        for entity in isa.entities.values()
        if isinstance(entity, ControlRegister)
        or (
            isinstance(entity, Field)
            and entity.path.parent is not None
            and isinstance(isa.get(entity.path.parent), ControlRegister)
        )
    )


def _base(files: _Files, base: Unit, extension_types: tuple[str, ...]) -> list[ProjectModule]:
    isa = files.isa
    out = directory(base)
    return [
        ProjectModule("base_gen_state", ("base_gen_types", *extension_types), (f"{out}/state.sail",)),
        ProjectModule("core", ("base_gen_state",), files.known(base, _CORE) + files.beside(base, _groups(isa))),
        ProjectModule("sys", ("core",), files.known(base, _SYSTEM)),
        ProjectModule("base_gen_ea", ("sys",), (f"{out}/ea.sail",)),
        ProjectModule("base_ea", ("base_gen_ea",), files.known(base, _EA)),
        ProjectModule("base_gen_controls", ("base_ea",), (f"{out}/controls.sail",)),
        ProjectModule(
            "base_control_registers",
            ("base_gen_controls",),
            files.known(base, _CONTROL_REGISTERS) + files.beside(base, _control_registers(isa)),
        ),
        ProjectModule("base_gen_inst_helpers", ("base_control_registers",), (f"{out}/inst_helpers.sail",)),
        ProjectModule(
            "base_inst_bodies",
            ("base_gen_inst_helpers",),
            files.known(base, _INSTRUCTIONS) + files.beside(base, isa.instructions()),
        ),
        ProjectModule("base_gen_inst_dispatch", ("base_inst_bodies",), (f"{out}/inst_dispatch.sail",)),
    ]


def _extension(files: _Files, unit: Unit, requires: tuple[str, ...]) -> list[ProjectModule]:
    isa = files.isa
    name = unit.package_name
    out = directory(unit)
    return [
        ProjectModule(f"{name}_gen_state", requires, (f"{out}/state.sail",)),
        ProjectModule(f"{name}_regs", (f"{name}_gen_state",), files.beside(unit, _groups(isa))),
        ProjectModule(f"{name}_core", (f"{name}_regs",), files.known(unit, (f"{name}.sail",))),
        ProjectModule(f"{name}_gen_ea", (f"{name}_core",), (f"{out}/ea.sail",)),
        ProjectModule(f"{name}_ea", (f"{name}_gen_ea",), files.known(unit, (_EXTENSION_EA,))),
        ProjectModule(f"{name}_gen_controls", (f"{name}_ea",), (f"{out}/controls.sail",)),
        ProjectModule(
            f"{name}_control_registers", (f"{name}_gen_controls",), files.beside(unit, _control_registers(isa))
        ),
        ProjectModule(f"{name}_gen_inst_helpers", (f"{name}_control_registers",), (f"{out}/inst_helpers.sail",)),
        ProjectModule(f"{name}_inst_bodies", (f"{name}_gen_inst_helpers",), files.beside(unit, isa.instructions())),
        ProjectModule(f"{name}_gen_inst_dispatch", (f"{name}_inst_bodies",), (f"{out}/inst_dispatch.sail",)),
    ]


def project(isa: Isa, output: Path) -> Project:
    """The Sail project of `isa` whose generated files are under `output`."""
    files = _Files(isa, output)
    base = isa.base_unit
    extensions = tuple(unit for unit in isa.units.elements if not unit.is_base)

    modules = [
        ProjectModule("prelude", (), files.known(base, _PRELUDE)),
        ProjectModule("base_gen_types", ("prelude",), (f"{directory(base)}/types.sail",)),
    ]
    for unit in extensions:
        name = unit.package_name
        depends = tuple(f"{found.target.package_name}_types" for found in unit.depends if not found.target.is_base)
        modules += [
            ProjectModule(
                f"{name}_gen_types", ("prelude", "base_gen_types", *depends), (f"{directory(unit)}/types.sail",)
            ),
            ProjectModule(f"{name}_types", (f"{name}_gen_types",), files.known(unit, (_EXTENSION_TYPES,))),
        ]
    modules += _base(files, base, tuple(f"{unit.package_name}_types" for unit in extensions))

    last: dict[str, str] = {}
    for unit in extensions:
        name = unit.package_name
        depends = tuple(last[found.target.package_name] for found in unit.depends if not found.target.is_base)
        modules += _extension(files, unit, ("base_gen_inst_dispatch", f"{name}_types", *depends))
        last[name] = f"{name}_gen_inst_dispatch"

    modules += [
        ProjectModule("postlude", ("base_gen_inst_dispatch", *last.values()), files.known(base, _POSTLUDE)),
        ProjectModule("unit_tests", ("postlude",), files.unit_tests(base)),
    ]
    return Project(tuple(modules))
