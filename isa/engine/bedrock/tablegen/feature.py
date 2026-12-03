"""A subtarget feature and an assembler predicate for each CPUID field that an instruction form requires."""

from __future__ import annotations

from collections.abc import Iterable

from bedrock.cpuid.field import CpuidField
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.isa import IsaSpec
from bedrock.tablegen.td import Record, identifier, string


class Features:
    def __init__(self, spec: IsaSpec, instructions: Iterable[Instruction]) -> None:
        fields = {
            field.path: field
            for instruction in instructions
            for form in instruction.forms
            for field in form.requirements
        }
        self._names: dict[str, str] = {}
        for path, field in sorted(fields.items()):
            name = identifier(field.identity)
            if name in self._names.values():
                raise LoadError(f"{path}: two required CPUID fields are both named {field.identity}")
            self._names[path] = name
        # A unit's availability implies the availability of the units it depends on.
        self._implies: dict[str, list[str]] = {}
        for unit in spec.units:
            if unit.availability is not None:
                self._implies[unit.availability.path] = [
                    dependency.get().availability.path
                    for dependency in unit.depends
                    if dependency.get().availability is not None
                ]
        self.fields = fields

    def predicate(self, field: CpuidField) -> str:
        return "Has" + self._names[field.path]

    def _ordered(self) -> list[str]:
        """The field paths with each one after the fields that its unit's dependencies make available."""
        ordered: list[str] = []

        def visit(path: str) -> None:
            if path in ordered or path not in self._names:
                return
            for other in self._implies.get(path, []):
                visit(other)
            ordered.append(path)

        for path in self._names:
            visit(path)
        return ordered

    def records(self) -> list[Record]:
        records: list[Record] = []
        for path in self._ordered():
            name = self._names[path]
            implies = ", ".join(
                "Feature" + self._names[other] for other in self._implies.get(path, []) if other in self._names
            )
            records.append(
                Record(
                    "Feature" + name,
                    [
                        f"SubtargetFeature<{string(name.lower().replace('_', '-'))}, {string('Has' + name)}, "
                        f"{string('true')}, {string('CPUID ' + self.fields[path].identity)}, [{implies}]>"
                    ],
                )
            )
            records.append(
                Record(
                    "Has" + name,
                    [
                        f"Predicate<{string('Subtarget->has' + name + '()')}>",
                        f"AssemblerPredicate<(all_of Feature{name}), {string(name)}>",
                    ],
                )
            )
        return records
