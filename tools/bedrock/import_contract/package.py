"""The engine packages of the instruction set's modules, found in the declaration tree."""

from collections.abc import Mapping
from pathlib import Path

ISA = Path(__file__).resolve().parents[3] / "isa"
BASE_PACKAGE = "bedrock.isa"


def _package(engine: Path) -> str | None:
    # An extension's engine holds one package under `bedrock`; an extension without an engine has none.
    root = engine / "bedrock"
    if not root.is_dir():
        return None
    names = sorted(path.name for path in root.iterdir() if path.is_dir() and path.name != "__pycache__")
    if len(names) != 1:
        raise ValueError(f"{root} holds {names}, not one package")
    return f"bedrock.{names[0]}"


def extension_packages() -> Mapping[str, str]:
    """Each extension that has an engine, by its directory name, mapped to its package."""
    packages: dict[str, str] = {}
    for path in sorted((ISA / "extensions").glob("*/extension.yaml")):
        package = _package(path.parent / "engine")
        if package is not None:
            packages[path.parent.name] = package
    return packages
