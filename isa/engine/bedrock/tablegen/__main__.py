"""python -m bedrock.tablegen <spec root> (<output directory> | --llvm-project <checkout> [--check]): writes the
TableGen files of the Bedrock target to the output directory, or to the target's Generated directory of an
llvm-project checkout. With --check it writes nothing and reports each file of the checkout that differs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.errors import LoadError
from bedrock.isa import load_isa
from bedrock.tablegen.generate import generate

# Where an llvm-project checkout keeps the generated files of the Bedrock target.
GENERATED = Path("llvm/lib/Target/Bedrock/Generated")


def stale(files: dict[str, str], directory: Path) -> list[Path]:
    """The paths in directory that differ from files: a file with other text, a missing one and an extra one."""
    found = {path.name for path in directory.glob("*.td")} if directory.is_dir() else set()
    differing = [
        directory / name
        for name, text in files.items()
        if not (directory / name).is_file() or (directory / name).read_text(encoding="utf-8") != text
    ]
    return sorted(differing + [directory / name for name in found - files.keys()])


def write(files: dict[str, str], directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.glob("*.td"):
        if path.name not in files:
            path.unlink()
    for name, text in files.items():
        (directory / name).write_text(text, encoding="utf-8")


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m bedrock.tablegen")
    parser.add_argument("root", type=Path, help="the spec root")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("output", type=Path, nargs="?", help="the output directory")
    target.add_argument("--llvm-project", type=Path, help="an llvm-project checkout with the Bedrock target")
    parser.add_argument("--check", action="store_true", help="with --llvm-project, report the files that differ")
    options = parser.parse_args(arguments)
    if options.check and options.llvm_project is None:
        parser.error("--check takes --llvm-project")
    try:
        files = generate(load_isa(options.root.resolve()))
    except LoadError as error:
        print(error, file=sys.stderr)
        return 1
    if options.llvm_project is None:
        write(files, options.output)
        return 0
    directory = options.llvm_project / GENERATED
    if options.check:
        differing = stale(files, directory)
        for path in differing:
            print(f"{path}: differs from the specification", file=sys.stderr)
        return 1 if differing else 0
    write(files, directory)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
