"""python -m bedrock.tablegen <spec root> <output directory>: writes the TableGen files of the Bedrock target."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.errors import LoadError
from bedrock.isa import load_isa
from bedrock.tablegen.generate import generate


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m bedrock.tablegen")
    parser.add_argument("root", type=Path, help="the spec root")
    parser.add_argument("output", type=Path, help="the output directory")
    options = parser.parse_args(arguments)
    try:
        files = generate(load_isa(options.root.resolve()))
    except LoadError as error:
        print(error, file=sys.stderr)
        return 1
    options.output.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (options.output / name).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
