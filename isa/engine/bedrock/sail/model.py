"""The files of the Sail model in the order Sail reads them, and the Sail documentation bundle of the model.

Sail needs a definition before its use. The model is read in this order: the base settings, the generated types and
state, the Sail beside the declarations of state and memory (with each register group's group.sail and each control
register's control_register.sail), the generated functions and decode, the Sail of each instruction that acts on the
execution of other instructions with the generated functions that call it, the Sail beside the declarations of
operations, the generated CPUID results, which read the implementation parameters that the Sail before them declares,
each instruction's instruction.sail, then the generated execution of a decoded instruction, the generated state of the
model, which holds every register that the files before it declare, and the step from one instruction to the next. A
unit's file is read when it exists at its known path (U-019); no directory is listed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.sail import cpuid
from bedrock.sail.decode import decode, execute
from bedrock.sail.generate import (
    INSTRUCTION_FILE,
    UNIT_INSTRUCTION_FILE,
    beside,
    control_register_files,
    declarations,
    execution,
    execution_files,
    functions,
    group_files,
    model_state,
    sail_instructions,
)

SAIL = "sail"
# Beside base.yaml: the settings of the model and the functions every part uses.
SETTINGS = "base.sail"
# Beside the declarations of state and memory, relative to a unit's root.
STATE = (
    "event/event.sail",
    "debug/trigger_slot.sail",
    "page_table/page_table.sail",
    "stack_records/stack_record.sail",
)
# Beside the declarations of operations, relative to a unit's root.
OPERATIONS = (
    "condition_code.sail",
    "memory_order.sail",
    UNIT_INSTRUCTION_FILE,
    "event/entry.sail",
    "size.sail",
    "float_condition.sail",
    "ea/ea.sail",
)
# After the Sail of every instruction: the execution of an instruction and the step from one instruction to the next.
EXECUTION_LOOP = ("instructions/step.sail",)
BUNDLE = "doc.json"
# The files that the model generates from the declarations, in the directory that write_model writes.
GENERATED = (
    "declarations.sail",
    "functions.sail",
    "decode.sail",
    "execution.sail",
    "cpuid.sail",
    "execute.sail",
    "state.sail",
)


def write_model(spec: IsaSpec, root: Path, directory: Path) -> list[str]:
    """Writes the generated Sail into directory. Returns every file of the model in reading order, each relative to
    root, also when directory is outside root: Sail gives the location of a definition only in a file named by a
    relative path.
    """
    directory.mkdir(parents=True, exist_ok=True)
    generated = tuple(directory / name for name in GENERATED)
    generated[0].write_text(declarations(spec))
    generated[1].write_text(functions(spec, root))
    generated[2].write_text(decode(spec))
    generated[3].write_text(execution(spec, root))
    generated[4].write_text(
        "\n".join(["// Generated from the declarations. Do not edit.", "", *cpuid.functions(spec, root)])
    )
    generated[5].write_text(execute(spec, root))
    own = [_relative(file, root) for file in generated]

    def present(names: tuple[str, ...]) -> list[str]:
        return [f"{unit.root}/{name}" for unit in spec.units for name in names if (root / unit.root / name).is_file()]

    before = [
        *present((SETTINGS,)),
        own[0],
        *present(STATE),
        *group_files(spec, root),
        *control_register_files(spec, root),
        own[1],
        own[2],
        *execution_files(spec, root),
        own[3],
        *present(OPERATIONS),
    ]
    _check_parameters(spec, root, before)
    read = [
        *before,
        *cpuid.files(spec, root),
        own[4],
        *(beside(instruction, INSTRUCTION_FILE) for instruction in sail_instructions(spec, root)),
        own[5],
    ]
    generated[6].write_text(model_state((root / file).read_text() for file in read))
    return [*read, own[6], *present(EXECUTION_LOOP)]


@dataclass(frozen=True)
class Bundle:
    """The files of the model in reading order, the ones among them that the model generates, and its Sail
    documentation bundle (the JSON of sail --doc).
    """

    files: tuple[str, ...]
    generated: frozenset[str]
    data: dict[str, Any]


def bundle(spec: IsaSpec, root: Path, directory: Path) -> Bundle:
    """Type-checks the model with Sail and returns its documentation bundle, with each definition's source text and
    location (sail --doc --doc-embed plain --doc-embed-with-location). Every file of the model is documented.
    """
    executable = shutil.which(SAIL)
    if executable is None:
        raise RuntimeError(f"{SAIL} is not on PATH; the model needs Sail 0.20.2")
    files = write_model(spec, root, directory)
    output = directory / "doc"
    command = [executable, "--doc", "--doc-embed", "plain", "--doc-embed-with-location", "-o", str(output)]
    for file in files:
        command += ["--doc-file", file]
    result = subprocess.run([*command, *files], cwd=root, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"sail failed on the model:\n{result.stdout}{result.stderr}")
    generated = frozenset(_relative(directory / name, root) for name in GENERATED)
    return Bundle(tuple(files), generated, json.loads((output / BUNDLE).read_text()))


def _check_parameters(spec: IsaSpec, root: Path, files: list[str]) -> None:
    """Each CPUID field that names a parameter names a register of the Sail that the model reads before the CPUID
    results.
    """
    registers = {
        name
        for file in files
        for name in re.findall(r"^register\s+([A-Za-z_][A-Za-z0-9_]*)\b", (root / file).read_text(), re.M)
    }
    for path, parameter in cpuid.parameters(spec):
        if parameter not in registers:
            raise LoadError(f"{path}: the parameter {parameter} is not a register of the Sail beside the declarations")


def _relative(file: Path, root: Path) -> str:
    return os.path.relpath(file.resolve(), root.resolve())
