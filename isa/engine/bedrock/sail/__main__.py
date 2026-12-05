"""CLI entry point: `python3 -m bedrock.sail <spec root> <output>` (Contract 1)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.declaration.error import LoadError
from bedrock.sail import generate, write
from bedrock.specification import load_isa


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m bedrock.sail")
    parser.add_argument("root", type=Path, help="the spec root")
    parser.add_argument("output", type=Path, help="the output directory, such as build/sail")
    options = parser.parse_args(arguments)
    output = options.output.resolve()
    try:
        files = generate(load_isa(options.root.resolve()), output)
    except LoadError as error:
        print(error, file=sys.stderr)
        return 1
    write(files, output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
