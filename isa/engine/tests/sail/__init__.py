"""Tests for the Sail that the declarations give (`bedrock.sail`, Contract 1)."""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Protocol

import pytest

from bedrock.sail import generate, write
from bedrock.sail.__main__ import main
from bedrock.specification import Isa, load_isa

SPEC_ROOT = Path(__file__).resolve().parents[4]
GENERATORS = (
    SPEC_ROOT / "isa/engine/bedrock/sail",
    *sorted(SPEC_ROOT.glob("isa/extensions/*/engine/bedrock/*/sail")),
)
UNITS = (
    "base",
    "extensions/fp",
    "extensions/vector",
    "extensions/wait",
    "extensions/cfi",
    "extensions/fptransa",
    "extensions/vectorfp",
)
FILES = ("types", "state", "ea", "controls", "inst_helpers", "inst_dispatch")

# What Sail source looks like: a declaration keyword before a name, a clause, a match arm or mapping, a type or call.
SAIL_SYNTAX = re.compile(
    r"\bscattered\s+(function|union|enum|mapping)\b"
    r"|\b(function|union|enum|mapping)\s+clause\b"
    r"|\b(val|register|bitfield|mapping|let)\s+\w+\s*:"
    r"|\b(enum|struct|newtype|union)\s+\w+\s*="
    r"|\bfunction\s+\w+\s*\("
    r"|=>|<->"
    r"|\b(bits|zeros|to_bits|Some|None)\("
)


class _Tree(Protocol):
    def write(self, relative: str, body: str) -> None: ...
    def load(self) -> Isa: ...


type _MakeTree = Callable[..., _Tree]


@pytest.fixture(scope="module")
def output(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("sail")


@pytest.fixture(scope="module")
def generated(isa_spec: Isa, output: Path) -> Mapping[str, str]:
    return generate(isa_spec, output)


def _sail_binary() -> str | None:
    found = shutil.which("sail")
    if found is not None:
        return found
    installed = Path.home() / ".opam/default/bin/sail"
    return str(installed) if installed.is_file() else None


def test_generates_the_project_and_six_files_of_each_unit(generated: Mapping[str, str]) -> None:
    assert set(generated) == {"bedrock.sail_project", *(f"{unit}/{name}.sail" for unit in UNITS for name in FILES)}


def test_same_files_from_the_same_declarations(isa_spec: Isa, output: Path, generated: Mapping[str, str]) -> None:
    assert generate(isa_spec, output) == generated


def test_cli_writes_the_project_and_the_files(spec_root: Path, tmp_path: Path) -> None:
    assert main([str(spec_root), str(tmp_path)]) == 0
    assert (tmp_path / "bedrock.sail_project").is_file()
    assert (tmp_path / "base/types.sail").is_file()
    assert (tmp_path / "extensions/vectorfp/inst_dispatch.sail").is_file()


def test_base_holds_no_extension_concept(generated: Mapping[str, str]) -> None:
    base = "\n".join(generated[f"base/{name}.sail"] for name in FILES)
    for name in (
        "FSTATUS",
        "FFLAGS",
        "FP_STATE_MODIFIED",
        "VECTOR_STATE_MODIFIED",
        "max_vlen",
        "LANDING_PENDING",
        "FLOAT_CONDITION",
        "fea_form",
        "vea_form",
    ):
        assert name not in base


def test_fields_an_extension_adds_to_a_base_layout_go_to_the_extension(generated: Mapping[str, str]) -> None:
    # CFI adds SAVED_LANDING_PENDING to UINFO with `augments` (U-089).
    assert "SAVED_LANDING_PENDING" not in generated["base/types.sail"]
    assert re.search(
        r"bitfield cr_uinfo_bits_cfi : bits\(64\) = \{\s*SAVED_LANDING_PENDING : 32 \.\. 32\s*\}",
        generated["extensions/cfi/types.sail"],
    )


def test_tables_with_the_same_row_name_have_their_own_constructors(generated: Mapping[str, str]) -> None:
    assert re.search(r"\bCONDITION_CODE_EQ <-> 0b0010\b", generated["base/types.sail"])
    assert re.search(r"\bFLOAT_CONDITION_EQ <-> 0b0010\b", generated["extensions/fp/types.sail"])


def test_registers_of_control_registers_and_their_reset(generated: Mapping[str, str]) -> None:
    state = generated["base/state.sail"]
    assert "register BOOTPC : bits(64)" in state
    cold = state[state.index("function apply_cold_reset_base") :]
    cold = cold[: cold.index("\n}\n")]
    # BOOTPC takes the platform's value at cold reset, and PC takes BOOTPC's value after it.
    assert cold.index("BOOTPC = reset_platform_BOOTPC()") < cold.index("PC = BOOTPC")


def test_group_write_calls_the_hand_written_written_hook(make_tree: _MakeTree, tmp_path: Path) -> None:
    tree = make_tree()
    without = generate(tree.load(), tmp_path / "out")
    assert "written_FLOAT" not in without["extensions/fp/state.sail"]

    tree.write("isa/extensions/fp/registers/float/group.sail", "function written_FLOAT() = ()\n")
    files = generate(tree.load(), tmp_path / "out")
    write_float = files["extensions/fp/state.sail"]
    write_float = write_float[write_float.index("function write_reg_float") :]
    assert "written_FLOAT()" in write_float[: write_float.index("\n}\n")]
    project = files["bedrock.sail_project"]
    module = project[project.index("fp_regs {") :]
    assert '"../isa/extensions/fp/registers/float/group.sail"' in module[: module.index("}")]


def test_cpuid_result_reads_class_leaf_and_index_of_the_selector(generated: Mapping[str, str]) -> None:
    # The implementation class (2), leaf ADDRESS_WIDTHS (3), index 1: class in bits 63..32, leaf in 31..16.
    prefix = format((2 << 16) | 3, "048b")
    assert re.search(
        rf"function clause cpuid_result\(selector if selector\[63 \.\. 16\] == 0b{prefix} "
        r"& unsigned\(selector\[15 \.\. 0\]\) >= 1 & unsigned\(selector\[15 \.\. 0\]\) <= 1\)",
        generated["base/state.sail"],
    )


def test_a_one_byte_extended_descriptor_is_the_first_byte(generated: Mapping[str, str]) -> None:
    # SEGZERO is `1sss0011`, one byte of the two-byte extended descriptor.
    ea = generated["base/ea.sail"]
    decode = ea[ea.index("function decode_ea_extended") :]
    assert "if (descriptor & 0b1000111100000000) == 0b1000001100000000 then" in decode


def test_an_unlisted_instruction_is_generated(generated: Mapping[str, str]) -> None:
    assert "VADD" not in {found.identity for found in load_isa(SPEC_ROOT).instructions()}
    assert "val vadd_form_0 :" in generated["extensions/vector/inst_helpers.sail"]
    assert "union clause instruction = VADD_form_0 :" in generated["extensions/vector/inst_dispatch.sail"]


def test_sail_reads_the_project_and_the_files(isa_spec: Isa, tmp_path: Path) -> None:
    sail = _sail_binary()
    if sail is None:
        pytest.skip("sail is not installed")
    files = generate(isa_spec, tmp_path)
    write(files, tmp_path)
    listed = subprocess.run(
        [sail, "--all-modules", "--list-files", "--project", str(tmp_path / "bedrock.sail_project")],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
    )
    assert listed.returncode == 0, listed.stderr
    order = listed.stdout.split()
    assert order.index(str(tmp_path / "extensions/fp/state.sail")) < order.index(
        str(tmp_path / "extensions/fptransa/state.sail")
    )
    assert order.index(str(tmp_path / "extensions/vector/state.sail")) < order.index(
        str(tmp_path / "extensions/vectorfp/state.sail")
    )
    for path, text in files.items():
        if not path.endswith(".sail") or not text:
            continue
        checked = tmp_path / "check.sail"
        checked.write_text("default Order dec\n$include <prelude.sail>\n" + text, encoding="utf-8")
        result = subprocess.run(
            [sail, "--no-color", "--just-check", str(checked)],
            capture_output=True,
            text=True,
            check=False,
            cwd=tmp_path,
        )
        message = result.stdout + result.stderr
        assert "Syntax error" not in message and "Lexical error" not in message, f"{path}:\n{message}"


def test_the_types_of_all_units_type_check(isa_spec: Isa, tmp_path: Path) -> None:
    # The types files use nothing hand-written, so Sail checks them with its own prelude alone.
    sail = _sail_binary()
    if sail is None:
        pytest.skip("sail is not installed")
    files = generate(isa_spec, tmp_path)
    checked = tmp_path / "types.sail"
    checked.write_text(
        "default Order dec\n$include <prelude.sail>\n" + "".join(files[f"{unit}/types.sail"] for unit in UNITS),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sail, "--no-color", "--just-check", str(checked)], capture_output=True, text=True, check=False, cwd=tmp_path
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _docstrings(tree: ast.AST) -> set[int]:
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def test_no_sail_source_in_python() -> None:
    found: list[str] = []
    for root in GENERATORS:
        for module in sorted(root.rglob("*.py")):
            tree = ast.parse(module.read_text(encoding="utf-8"))
            docstrings = _docstrings(tree)
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and id(node) not in docstrings
                    and SAIL_SYNTAX.search(node.value)
                ):
                    found.append(f"{module.relative_to(SPEC_ROOT)}:{node.lineno}: {node.value!r}")
    assert not found
