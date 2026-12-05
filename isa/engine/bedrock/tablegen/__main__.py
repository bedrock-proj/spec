"""CLI entry point: `python3 -m bedrock.tablegen <spec root> (<output> | --llvm-project <dir> [--check])`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.declaration.error import LoadError
from bedrock.specification import load_isa
from bedrock.tablegen import generate
from bedrock.tablegen.checkout import GENERATED, stale, write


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
