"""The CPUID results of the model, as the CPUID Feature Discovery chapter gives (U-012).

The implementation value of each result is model state: a register CPUID_<LEAF>_<INDEX> of the fields that no
implementation parameter gives, and for a range of indices a list of the results from its first index. A field whose
declaration names a parameter takes the value of that register of the Sail beside the declaration that uses it. The
header of each leaf comes from the declarations: MAX_CLASS is the greatest class of this specification, MAX_LEAF the
greatest leaf of the class and MAX_INDEX the greatest index of the leaf, where a range counts up to its last listed
result. Reserved bits read as 0, and a class, leaf or index that no declaration gives reads as 0.

An extension's discovery leaf is the leaf that its availability bit gives (ExtensionDirectoryLeaf.discovery_leaves),
with the indices that the extension declares and the results that its engine's Sail module gives
(discovery_results(unit)). That module can also give the checks of an instruction that the execution makes after the
privilege check (execute_checks(spec, instruction)).

A leaf whose index predicates give the availability of registers (the counter IDs of RDPMC) has a read of the register
of an index, read_<LEAF>(index).
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from bedrock.cpuid.cpuid_class import CpuidClass
from bedrock.cpuid.cpuid_class.extension import ExtensionClass
from bedrock.cpuid.field import CpuidField, CpuidFieldKind
from bedrock.cpuid.fixed_field import FixedField
from bedrock.cpuid.index import CpuidIndex
from bedrock.cpuid.kind import CPUID_INDICES
from bedrock.cpuid.leaf import CpuidLeaf, InformationLeaf
from bedrock.cpuid.leaf.extension_directory import ExtensionDirectoryLeaf
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand import Operand
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.register import Register
from bedrock.unit import Unit
from bedrock.value_set import ValueRange

PREFIX = "CPUID_"
RESULT_BITS = CpuidIndex.result_bits
# An extension's Sail module: bedrock.<directory>.sail.
EXTENSION_MODULE = "bedrock.{directory}.sail"
HELPER = '$[sail_helper "CPUID"]'
# Beside the declaration of a CPUID leaf or index: valid_<REGISTER>(value), which the value of the implementation meets.
VALID_FILE = "cpuid.sail"
# The first class that the implementation defines (CPUID Feature Discovery chapter).
IMPLEMENTATION_CLASSES = 0x80000000


@dataclass(frozen=True)
class ResultField:
    """A field of a result: a parameter gives its value, or the specification fixes it (value), or the implementation
    state holds it.
    """

    name: str
    msb: int
    lsb: int
    parameter: str | None = None
    value: int | None = None


@dataclass(frozen=True)
class DiscoveryResult:
    """A result of an extension's discovery leaf that the extension's engine gives: its index, its name in the leaf,
    its fields and a Sail condition on its value (named value) that the implementation value meets.
    """

    index: int
    name: str
    fields: tuple[FixedField, ...]
    constraint: str | None = None


@dataclass(frozen=True)
class _Result:
    index: int | ValueRange
    register: str
    fields: tuple[ResultField, ...]
    constraints: tuple[str, ...] = ()

    @property
    def state(self) -> tuple[ResultField, ...]:
        """The fields that the state register holds: those that no parameter gives and that the specification does not
        fix.
        """
        return tuple(field for field in self.fields if field.parameter is None and field.value is None)

    @property
    def last(self) -> int:
        return self.index if isinstance(self.index, int) else self.index.end


@dataclass(frozen=True)
class _Leaf:
    name: str
    class_value: int
    number: int
    header: tuple[FixedField, ...]
    results: tuple[_Result, ...]


def register_name(owner: str, name: str) -> str:
    """The state register of a result named name in the leaf of owner (a leaf, or an extension's discovery leaf)."""
    return f"{PREFIX}{owner}_{name}"


def result_function(owner: str, name: str) -> str:
    """The function that gives the value of a fixed result named name in the leaf of owner."""
    return f"cpuid_{owner}_{name}"


def _modules(spec: IsaSpec) -> list[ModuleType]:
    """The Sail module of each extension whose engine has one."""
    modules = []
    for unit in spec.extensions:
        name = EXTENSION_MODULE.format(directory=Path(unit.root).name)
        try:
            modules.append(importlib.import_module(name))
        except ModuleNotFoundError as error:
            if error.name is None or not name.startswith(error.name):
                raise
    return modules


def execute_checks(spec: IsaSpec, instruction: Instruction) -> list[str]:
    """The Sail statements that the extensions' Sail modules give for an instruction."""
    checks = [getattr(module, "execute_checks", None) for module in _modules(spec)]
    return [line for check in checks if check is not None for line in check(spec, instruction)]


def extension_functions(spec: IsaSpec) -> list[str]:
    """The Sail functions that the extensions' Sail modules give from their declarations, after the Sail of every
    instruction: a function whose val the Sail of the extension declares.
    """
    given = [getattr(module, "functions", None) for module in _modules(spec)]
    return [line for make in given if make is not None for line in make(spec)]


def extension_declarations(spec: IsaSpec, table_type: Callable[[Any], str]) -> list[str]:
    """The Sail declarations that the extensions' Sail modules give from the extensions' own declaration kinds;
    table_type names the Sail type of a value table.
    """
    given = [getattr(module, "declarations", None) for module in _modules(spec)]
    return [line for declare in given if declare is not None for line in declare(spec, table_type)]


def operand_argument(spec: IsaSpec, operand: Operand, ops: str, explicit: str | None) -> str | None:
    """The Sail argument that an extension's Sail module gives for an operand of an extension's own kind, from the
    struct ops of the decoded operands and, for an operand that can address memory, its explicit_operand, a Sail
    value; None when no module gives one.
    """
    for module in _modules(spec):
        given = getattr(module, "operand_argument", None)
        argument = given(spec, operand, ops, explicit) if given is not None else None
        if argument is not None:
            return argument
    return None


def _declared_result(owner: str, index: CpuidIndex) -> _Result:
    assert index.layout is not None
    fields = tuple(
        ResultField(field.name, run.msb, run.lsb, field.parameter, field.value)
        for letter, field in index.fields.labelled()
        for run in (index.layout.run(letter),)
    )
    if isinstance(index.index, ValueRange) and any(field.parameter is not None for field in fields):
        raise LoadError(f"{index.path}: a range of indices has no field that a parameter gives")
    return _Result(index.index, register_name(owner, index.identity), fields)


def _leaves(spec: IsaSpec) -> list[_Leaf]:
    classes = [entity for entity in spec.registry if isinstance(entity, CpuidClass)]
    leaves = []
    for cpuid_class in classes:
        for leaf in cpuid_class.leaves:
            results = [_declared_result(leaf.identity, index) for index in leaf.indices]
            if isinstance(leaf, ExtensionDirectoryLeaf):
                results = [_directory_dependencies(spec, result, leaf) for result in results]
            leaves.append(_Leaf(leaf.identity, cpuid_class.value, leaf.leaf, leaf.header, tuple(results)))
        if isinstance(cpuid_class, ExtensionClass):
            numbers = cpuid_class.directory().discovery_leaves()
            for unit in spec.extensions:
                assert unit.availability is not None
                results = [_declared_result(unit.identity, index) for index in unit.content(CPUID_INDICES) or ()]
                for module in _modules(spec):
                    given = getattr(module, "discovery_results", None)
                    results += [_discovery_result(unit, result) for result in (given(unit) if given else [])]
                number = numbers[unit.availability.path]
                leaves.append(_Leaf(unit.identity, cpuid_class.value, number, InformationLeaf.header, tuple(results)))
    names = [result.register for leaf in leaves for result in leaf.results]
    if repeated := sorted({name for name in names if names.count(name) > 1}):
        raise LoadError(f"two CPUID results have the state register {repeated[0]}")
    return leaves


def _discovery_result(unit: Unit, given: DiscoveryResult) -> _Result:
    fields = tuple(ResultField(field.name, field.msb, field.lsb) for field in given.fields)
    constraints = (given.constraint,) if given.constraint is not None else ()
    return _Result(given.index, register_name(unit.identity, given.name), fields, constraints)


def _directory_dependencies(spec: IsaSpec, result: _Result, leaf: ExtensionDirectoryLeaf) -> _Result:
    """The availability bit of each extension implies the availability bit of each extension it depends on."""
    named = {field.path: field.name for index in leaf.indices for field in index.fields}
    constraints = []
    for unit in spec.extensions:
        assert unit.availability is not None
        own = named.get(unit.availability.path)
        if own is None or not any(field.name == own for field in result.fields):
            continue
        for dependency in unit.depends:
            target = dependency.get().availability
            assert target is not None
            constraints.append(f"value[{own}] == 0b0 | value[{named[target.path]}] == 0b1")
    return _Result(result.index, result.register, result.fields, tuple(constraints))


def _mask(fields: tuple[ResultField, ...]) -> str:
    mask = 0
    for field in fields:
        mask |= ((1 << (field.msb - field.lsb + 1)) - 1) << field.lsb
    return f"0x{mask:016X}"


def _bitfield(result: _Result) -> str:
    return f"{result.register}_value"


def declarations(spec: IsaSpec) -> list[str]:
    """The state of each result: a bitfield register of its state fields, or a list of the results of a range."""
    lines = []
    for leaf in _leaves(spec):
        for result in leaf.results:
            if isinstance(result.index, ValueRange):
                lines.append(f"register {result.register} : list(bits({RESULT_BITS})) = [||]")
            elif result.state:
                fields = ", ".join(
                    f"{field.name} : {field.msb}"
                    if field.msb == field.lsb
                    else f"{field.name} : {field.msb} .. {field.lsb}"
                    for field in result.state
                )
                lines += [
                    f"bitfield {_bitfield(result)} : bits({RESULT_BITS}) = {{{fields}}}",
                    f"register {result.register} : {_bitfield(result)}",
                ]
    return [*lines, ""]


def parameters(spec: IsaSpec) -> Iterator[tuple[str, str]]:
    """Each CPUID field that a parameter gives, by its path, with the name of the parameter."""
    for entity in spec.registry:
        if isinstance(entity, CpuidField) and entity.parameter is not None:
            yield entity.path, entity.parameter


def predicate(spec: IsaSpec, field: CpuidField) -> str:
    """A Sail condition that a predicate is 1 in the implementation."""
    if field.kind is not CpuidFieldKind.PREDICATE:
        raise LoadError(f"{field.path}: a required CPUID field is a predicate")
    index = spec.registry.get(field.path.split("#")[0])
    assert isinstance(index, CpuidIndex)
    if isinstance(index.index, ValueRange):
        raise LoadError(f"{field.path}: a required predicate is in a range of indices")
    if field.parameter is not None:
        raise LoadError(f"{field.path}: the decode reads a required predicate from the CPUID state, not a parameter")
    return f"{register_name(_owner(spec, index), index.identity)}[{field.name}] == 0b1"


def _owner(spec: IsaSpec, index: CpuidIndex) -> str:
    """The name of the leaf of an index: its leaf, or the extension whose discovery leaf it is in."""
    parent = spec.registry.get(index.path.rsplit("/", 1)[0])
    if isinstance(parent, CpuidLeaf):
        return parent.identity
    for unit in spec.extensions:
        if index.path.startswith(f"{unit.path}/"):
            return unit.identity
    raise LoadError(f"{index.path}: no leaf holds this CPUID index")


def _value(result: _Result, valid: set[str]) -> list[str]:
    """The body of the function that gives a fixed result: its state fields, then each field of a parameter and each
    field whose value the specification fixes. valid_<REGISTER> beside the declaration of the index, when valid names
    it, holds for the value of the implementation.
    """
    start = f"{result.register}.bits & {_mask(result.state)}" if result.state else f"sail_zeros({RESULT_BITS})"
    given = [field for field in result.fields if field.parameter is not None or field.value is not None]
    lines = [f"  {'var' if given else 'let'} value : bits({RESULT_BITS}) = {start};"]
    for field in given:
        width = field.msb - field.lsb + 1
        source = field.parameter if field.parameter is not None else field.value
        lines.append(f"  value[{field.msb} .. {field.lsb}] = get_slice_int({width}, {source}, 0);")
    if f"valid_{result.register}" in valid:
        lines.append(
            f'  assert(valid_{result.register}(value), "{result.register}: a value that the index does not allow");'
        )
    if result.constraints:
        typed = f"{_bitfield(result)}" if result.state else None
        if typed is None:
            raise LoadError(f"{result.register}: a constraint needs the fields of the state")
        lines.append(f"  let value : {typed} = Mk_{typed}(value);")
        for constraint in result.constraints:
            lines.append(f'  assert({constraint}, "{result.register}: {constraint}");')
        lines.append("  value.bits")
    else:
        lines.append("  value")
    return lines


def _header(leaf: _Leaf, leaves: list[_Leaf], valid: set[str]) -> list[str]:
    """The checks of the ranges of a leaf, then the statements that give its header in header. MAX_CLASS is the
    greatest class of this specification or of the implementation-defined results.
    """
    checks = []
    fixed = [result.last for result in leaf.results if isinstance(result.index, int)]
    counted = []
    for result in leaf.results:
        if isinstance(result.index, ValueRange):
            size = result.index.end - result.index.start + 1
            checks.append(
                f'  assert(cpuid_count({result.register}) <= {size}, "{result.register}: more than {size} results");'
            )
            if f"valid_{result.register}" in valid:
                checks.append(
                    f"  assert(valid_{result.register}({result.register}),"
                    f' "{result.register}: a value that the index does not allow");'
                )
            counted.append(f"{result.index.start - 1} + cpuid_count({result.register})")
    max_index = str(max(fixed, default=0))
    for term in counted:
        max_index = f"max_int({max_index}, {term})"
    values = {
        "MAX_CLASS": f"cpuid_max_class({max(other.class_value for other in leaves)})",
        "MAX_LEAF": str(max(other.number for other in leaves if other.class_value == leaf.class_value)),
        "MAX_INDEX": max_index,
    }
    lines = [f"  var header : bits({RESULT_BITS}) = sail_zeros({RESULT_BITS});"]
    for field in leaf.header:
        width = field.msb - field.lsb + 1
        lines.append(f"  header[{field.msb} .. {field.lsb}] = get_slice_int({width}, {values[field.name]}, 0);")
    return [*checks, *lines]


def files(spec: IsaSpec, root: Path) -> list[str]:
    """The Sail beside the declarations of the CPUID leaves (VALID_FILE beside a leaf) and indices (beside an index),
    relative to the spec root: the leaves first, in registry order.
    """
    from bedrock.sail.generate import beside  # generate imports this module

    found = [
        beside(entity, VALID_FILE)
        for kind in (CpuidLeaf, CpuidIndex)
        for entity in spec.registry
        if isinstance(entity, kind) and (root / beside(entity, VALID_FILE)).is_file()
    ]
    return list(dict.fromkeys(found))


def _valid(spec: IsaSpec, root: Path) -> set[str]:
    """The names that the Sail beside the CPUID declarations declares."""
    from bedrock.sail.generate import _declared  # generate imports this module

    return {name for file in files(spec, root) for name in _declared(root / file)}


def functions(spec: IsaSpec, root: Path) -> list[str]:
    """cpuid_result(selector): the result that CPUID gives for a query selector; a class from 0x80000000 gives the
    implementation-defined result that cpuid_implementation_results lists. Then the reads of the registers of each
    leaf's indices.
    """
    leaves = _leaves(spec)
    valid = _valid(spec, root)
    lines = [
        "// The implementation-defined results: a selector of a class from 0x80000000, and its result. A selector that",
        "// the list does not name gives 0.",
        f"register cpuid_implementation_results : list((bits({RESULT_BITS}), bits({RESULT_BITS}))) = [||]",
        "",
        f"val cpuid_implementation_result : (list((bits({RESULT_BITS}), bits({RESULT_BITS}))), bits({RESULT_BITS}))"
        f" -> bits({RESULT_BITS})",
        "function cpuid_implementation_result(results, selector) = match results {",
        f"  [||] => sail_zeros({RESULT_BITS}),",
        "  (listed, result) :: rest => {",
        f'    assert(unsigned(listed[63 .. 32]) >= {IMPLEMENTATION_CLASSES}, "an implementation-defined class");',
        "    if listed == selector then result else cpuid_implementation_result(rest, selector)",
        "  },",
        "}",
        "",
        "// The greatest of the class and the classes of the implementation-defined results.",
        "val cpuid_max_class : int -> int",
        "function cpuid_max_class(greatest) = {",
        "  var found : int = greatest;",
        "  var rest = cpuid_implementation_results;",
        "  while not(is_empty(rest)) do {",
        "    match rest {",
        "      (listed, _) :: others => { found = max_int(found, unsigned(listed[63 .. 32])); rest = others },",
        "      [||] => (),",
        "    }",
        "  };",
        "  found",
        "}",
        "",
        "// The result of the range at position n from its first index; 0 past its last listed result.",
        f"val cpuid_entry : (list(bits({RESULT_BITS})), int) -> bits({RESULT_BITS})",
        "function cpuid_entry(entries, n) = match entries {",
        f"  [||] => sail_zeros({RESULT_BITS}),",
        "  first :: rest => if n == 0 then first else cpuid_entry(rest, n - 1),",
        "}",
        "",
        f"val cpuid_count : list(bits({RESULT_BITS})) -> int",
        "function cpuid_count(entries) = match entries {",
        "  [||] => 0,",
        "  _ :: rest => 1 + cpuid_count(rest),",
        "}",
        "",
    ]
    arms = []
    for leaf in leaves:
        name = f"cpuid_{leaf.name}"
        tests = []
        for result in leaf.results:
            if isinstance(result.index, ValueRange):
                start, end = result.index.start, result.index.end
                tests.append(
                    (
                        f"{start} <= unsigned(index) & unsigned(index) <= {end}",
                        f"cpuid_entry({result.register}, unsigned(index) - {start}) & {_mask(result.fields)}",
                    )
                )
            else:
                function = f"cpuid_{result.register.removeprefix(PREFIX)}"
                lines += [f"val {function} : unit -> bits({RESULT_BITS})", f"function {function}() = {{"]
                lines += [*_value(result, valid), "}", ""]
                tests.append((f"index == 0x{result.index:04X}", f"{function}()"))
        checks = _header(leaf, leaves, valid)
        lines += [
            f"val {name} : bits(16) -> bits({RESULT_BITS})",
            f"function {name}(index) = {{",
            *checks,
            "  if index == 0x0000 then header else",
            *(f"  if {test} then {value} else" for test, value in tests),
            f"  sail_zeros({RESULT_BITS})",
            "}",
            "",
        ]
        arms.append(f"  (0x{leaf.class_value:08X}, 0x{leaf.number:04X}) => {name}(selector[15 .. 0]),")
    return [
        *lines,
        HELPER,
        f"val cpuid_result : bits({RESULT_BITS}) -> bits({RESULT_BITS})",
        "function cpuid_result(selector) = match (selector[63 .. 32], selector[31 .. 16]) {",
        *arms,
        f"  _ => if unsigned(selector[63 .. 32]) >= {IMPLEMENTATION_CLASSES}"
        f" then cpuid_implementation_result(cpuid_implementation_results, selector) else sail_zeros({RESULT_BITS}),",
        "}",
        "",
        *_index_registers(spec),
    ]


def _index_registers(spec: IsaSpec) -> list[str]:
    """read_<LEAF>(index) for each leaf with an index whose predicate gives the availability of a register: the register
    of the index. While the predicate is 0 the read raises the unavailable event of the decode, and an index of no such
    register raises the reserved-value event of the decode.
    """
    (table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
    unavailable, reserved = table.unavailable_event.get().identity, table.reserved_value_event.get().identity
    leaves: dict[str, list[str]] = {}
    for entity in spec.registry:
        if not isinstance(entity, Register) or entity.availability is None:
            continue
        field = entity.availability.get()
        index = spec.registry.get(field.path.split("#")[0])
        assert isinstance(index, CpuidIndex) and isinstance(index.index, int)
        value = entity.name if entity.bit_layout.layout is None else f"{entity.name}.bits"
        leaves.setdefault(_owner(spec, index), []).append(
            f"  0x{index.index:016X} => if {predicate(spec, field)} then {value} else raise_event({unavailable}),"
        )
    lines = []
    for leaf, arms in leaves.items():
        lines += [
            HELPER,
            f"val read_{leaf} : bits(64) -> bits(64)",
            f"function read_{leaf}(index) = match index {{",
            *arms,
            f"  _ => raise_event({reserved}),",
            "}",
            "",
        ]
    return lines
