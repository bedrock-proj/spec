"""python3 -m bedrock.assembler <spec> [line ...] [--ties]: list encodings for each source line or find ties."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.assembler import Assembler
from bedrock.assembler.selection import find_ties, taking
from bedrock.assembler.statement import read_statement
from bedrock.specification import read_isa


def main(arguments: list[str] | None = None) -> int:
    """CLI entry point for `python3 -m bedrock.assembler`."""
    parser = argparse.ArgumentParser(prog="python3 -m bedrock.assembler", description=__doc__)
    parser.add_argument("spec", type=Path, help="the spec directory")
    parser.add_argument("lines", nargs="*", help="lines of assembler source, one instruction statement each")
    parser.add_argument("--ties", action="store_true", help="list every line with more than one shortest encoding")
    parser.add_argument(
        "--address",
        type=lambda text: int(text, 0),
        default=0,
        help="the instruction address for a target (0)",
    )
    options = parser.parse_args(arguments)
    assembler = Assembler(read_isa(options.spec))
    status = 0
    for line in options.lines:
        try:
            encodings = taking(assembler.templates, read_statement(line), assembler.registers, options.address)
        except ValueError as error:
            print(error)
            status = 1
            continue
        print(line)
        if not encodings:
            print("  no encoding takes it")
            status = 1
            continue
        shortest = encodings[0].length
        count = sum(encoding.length == shortest for encoding in encodings)
        for encoding in encodings:
            print(f"{'*' if encoding.length == shortest else ' '} {encoding.describe()}")
        if count > 1:
            print(f"  {count} shortest encodings")
    if options.ties:
        listed = find_ties(assembler.templates)
        for tie in listed:
            print(tie.describe())
        print(f"{len(listed)} lines have more than one shortest encoding" if listed else "no line has more than one")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
