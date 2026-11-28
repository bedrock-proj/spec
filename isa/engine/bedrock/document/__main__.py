"""python -m bedrock.document <spec root> <output directory> [--chapter NAME ...] [--instruction NAME ...]: writes
main.tex and builds the PDF. With --chapter, the document holds only those chapters; with --instruction, it also holds
the Instruction Reference chapter with only those instructions. With either, one pdflatex run builds it, for a quick
look.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.document import reference, renderer, select
from bedrock.document.instruction import chosen_instructions
from bedrock.generator.build import build, preview
from bedrock.generator.document import write
from bedrock.isa import load_isa


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m bedrock.document")
    parser.add_argument("root", type=Path, help="the spec root")
    parser.add_argument("output", type=Path, help="the output directory")
    parser.add_argument(
        "--chapter",
        action="append",
        default=[],
        help="a chapter directory, by name or by path from the spec root; repeat for more",
    )
    parser.add_argument(
        "--instruction",
        action="append",
        default=[],
        help="an instruction, by name; the document holds the Instruction Reference chapter with only the named"
        " instructions and the parts of the extensions they are in, besides the chapters of --chapter; repeat for more",
    )
    options = parser.parse_args(arguments)
    root, output = options.root.resolve(), options.output.resolve()
    spec = load_isa(root)
    instructions = chosen_instructions(spec, options.instruction) if options.instruction else None
    document = select(reference(spec, root), spec, options.chapter, instructions)
    main_tex = write(document, renderer(spec, root, instructions), output)
    print((preview if options.chapter or options.instruction else build)(main_tex, root / "style"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
