"""Verify pyproject.toml portion lists match declared core, ISA, extensions, and ABIs."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

SPEC_ROOT = Path(__file__).resolve().parents[3]

# Areas whose layer-local `tests/` directory will be created during Phase 5 rewrites.
TEMPORARY_MISSING_TESTPATHS_BY_AREA: dict[str, tuple[str, ...]] = {
    "5.3_5.9_isa": ("isa/engine/tests",),
    "5.10_extensions": (
        "isa/extensions/cfi/engine/tests",
        "isa/extensions/fp/engine/tests",
        "isa/extensions/fptransa/engine/tests",
        "isa/extensions/vector/engine/tests",
    ),
    "5.11_elf": ("elf/engine/tests",),
    "5.12_c_abi": ("c/abi/engine/tests",),
}


def _extensions_with_engine() -> list[str]:
    listing = YAML(typ="safe").load(SPEC_ROOT / "isa/extensions/extension.yaml")
    assert isinstance(listing, list)
    declared = [str(name) for name in listing]

    actual_with_engine = {
        path.parent.name for path in (SPEC_ROOT / "isa/extensions").glob("*/engine") if path.is_dir()
    }
    undeclared = sorted(actual_with_engine - set(declared))
    assert not undeclared, f"extensions with engine/ missing from extension.yaml: {undeclared}"
    return sorted(ext for ext in declared if (SPEC_ROOT / "isa/extensions" / ext / "engine").is_dir())


def _pyproject() -> dict[str, Any]:
    return tomllib.loads((SPEC_ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_portion_lists_match_declarations() -> None:
    extensions = _extensions_with_engine()
    expected_portions = [
        "engine",
        "isa/engine",
        *[f"isa/extensions/{ext}/engine" for ext in extensions],
        "elf/engine",
        "c/abi/engine",
    ]
    data = _pyproject()

    wheel = data["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["packages"] == [f"{portion}/bedrock" for portion in expected_portions]
    assert wheel["dev-mode-dirs"] == expected_portions
    assert data["tool"]["pytest"]["ini_options"]["pythonpath"] == expected_portions
    assert data["tool"]["pyright"]["extraPaths"] == expected_portions
    assert data["tool"]["mypy"]["mypy_path"] == expected_portions

    disabled_testpaths = {
        path for paths in TEMPORARY_MISSING_TESTPATHS_BY_AREA.values() for path in paths
    }
    expected_testpaths = [
        f"{portion}/tests" for portion in expected_portions if f"{portion}/tests" not in disabled_testpaths
    ]
    assert data["tool"]["pytest"]["ini_options"]["testpaths"] == expected_testpaths

    contracts = data["tool"]["importlinter"]["contracts"]
    top_layers = next(
        contract
        for contract in contracts
        if contract["type"] == "layers" and contract.get("containers") == ["bedrock"]
    )
    assert top_layers["exhaustive"] is True
    assert sorted(top_layers["exhaustive_ignores"]) == extensions
