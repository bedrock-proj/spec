"""python3 -m bedrock.statement <spec> [line ...] [--ties]: the encodings that take each line of assembler source, the
shortest marked, and every line that more than one shortest encoding takes. It reads the declarations without the load
checks, so it runs on a spec whose load fails on such a line.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.isa import read_isa
from bedrock.register import Register
from bedrock.statement.encodings import templates
from bedrock.statement.parse import read, taking
from bedrock.statement.ties import ties


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m bedrock.statement", description=__doc__)
    parser.add_argument("spec", type=Path, help="the spec directory")
    parser.add_argument("lines", nargs="*", help="lines of assembler source, one instruction statement each")
    parser.add_argument("--ties", action="store_true", help="list every line with more than one shortest encoding")
    parser.add_argument(
        "--address", type=lambda text: int(text, 0), default=0, help="the instruction address for a target (0)"
    )
    options = parser.parse_args(arguments)
    spec = read_isa(options.spec)
    found = templates(spec.registry)
    registers = frozenset(entity.name.upper() for entity in spec.registry if isinstance(entity, Register))
    status = 0
    for line in options.lines:
        try:
            statement = read(line)
        except ValueError as error:
            print(error)
            status = 1
            continue
        encodings = taking(found, statement, registers, options.address)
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
        listed = ties(found)
        for tie in listed:
            print(tie.describe())
        print(f"{len(listed)} lines have more than one shortest encoding" if listed else "no line has more than one")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
